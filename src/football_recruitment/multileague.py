"""Build an indexed domestic catalog from independently validated league partitions."""

import argparse
from contextlib import closing
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import tempfile
from time import perf_counter
import tomllib
from typing import Protocol

from .dynamic import canonical_json
from .ingestion import FILES, acquire, digest
from .reporting import query, write_csv
from .similarity import spell_id
from .warehouse import build_database

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "config/wyscout-domestic.toml"
DEFAULT_RAW = ROOT / "data/raw/wyscout"
DEFAULT_CATALOG = ROOT / "data/processed/v1.3"
PIPELINE_VERSION = "2"
CATALOG_VERSION = "2"
CATALOG_SCHEMA = """
CREATE TABLE provider (provider_id TEXT PRIMARY KEY, licence TEXT NOT NULL);
CREATE TABLE competition (
    provider_id TEXT REFERENCES provider, competition_id INTEGER, name TEXT NOT NULL,
    country TEXT NOT NULL, PRIMARY KEY (provider_id, competition_id));
CREATE TABLE season (
    provider_id TEXT REFERENCES provider, season_id INTEGER, label TEXT NOT NULL,
    PRIMARY KEY (provider_id, season_id));
CREATE TABLE competition_season (
    scope TEXT PRIMARY KEY, provider_id TEXT NOT NULL, competition_id INTEGER NOT NULL,
    season_id INTEGER NOT NULL, age_reference_date TEXT NOT NULL, partition TEXT NOT NULL CHECK(partition != ''),
    UNIQUE (provider_id, competition_id, season_id),
    FOREIGN KEY (provider_id, competition_id) REFERENCES competition,
    FOREIGN KEY (provider_id, season_id) REFERENCES season);
CREATE TABLE player_identity (
    provider_id TEXT REFERENCES provider, native_id INTEGER, display_name TEXT,
    PRIMARY KEY (provider_id, native_id));
CREATE TABLE verified_player (
    identity_id TEXT PRIMARY KEY, evidence_reference TEXT NOT NULL);
CREATE TABLE player_identity_link (
    provider_id TEXT NOT NULL, native_id INTEGER NOT NULL,
    identity_id TEXT NOT NULL REFERENCES verified_player, evidence_reference TEXT NOT NULL,
    reviewed_at TEXT NOT NULL, PRIMARY KEY (provider_id, native_id),
    FOREIGN KEY (provider_id, native_id) REFERENCES player_identity);
CREATE TABLE team_identity (
    provider_id TEXT REFERENCES provider, native_id INTEGER, display_name TEXT NOT NULL,
    PRIMARY KEY (provider_id, native_id));
CREATE TABLE player_club_spell (
    spell_id TEXT PRIMARY KEY, scope TEXT NOT NULL REFERENCES competition_season,
    provider_id TEXT NOT NULL, player_id INTEGER NOT NULL, team_id INTEGER NOT NULL,
    position_group TEXT, minutes INTEGER NOT NULL CHECK(minutes >= 0),
    first_appearance_utc TEXT, last_appearance_utc TEXT,
    UNIQUE (scope, player_id, team_id),
    FOREIGN KEY (provider_id, player_id) REFERENCES player_identity,
    FOREIGN KEY (provider_id, team_id) REFERENCES team_identity);
CREATE INDEX spells_scope_position_exposure ON player_club_spell(scope, position_group, minutes);
CREATE INDEX spells_player ON player_club_spell(provider_id, player_id);
CREATE TABLE source_file (
    provider_id TEXT REFERENCES provider, doi TEXT, sha256 TEXT NOT NULL CHECK(length(sha256)=64),
    url TEXT NOT NULL, licence TEXT NOT NULL, PRIMARY KEY (provider_id, doi));
CREATE TABLE coverage (
    scope TEXT PRIMARY KEY REFERENCES competition_season, matches INTEGER NOT NULL,
    events INTEGER NOT NULL, profiles INTEGER NOT NULL, quarantined_team_matches INTEGER NOT NULL);
"""


class ProviderAdapter(Protocol):
    provider_id: str
    licence: str

    def discover(self) -> dict[str, dict]: ...
    def acquire_sources(self, offline: bool) -> list[dict]: ...
    def build_partition(self, path: Path, scope: dict, sources: list[dict]) -> dict: ...


@dataclass(frozen=True)
class WyscoutAdapter:
    config: Path = DEFAULT_CONFIG
    raw: Path = DEFAULT_RAW
    provider_id = "wyscout"
    licence = "CC BY 4.0"

    def discover(self):
        with self.config.open("rb") as stream:
            return tomllib.load(stream)["competition"]

    def acquire_sources(self, offline):
        fields = ("name", "url", "doi", "license", "size", "md5", "sha256")
        return [
            {key: receipt[key] for key in fields}
            for receipt in (acquire(file, self.raw, offline) for file in FILES)
        ]

    def build_partition(self, path, scope, sources):
        return build_database(path, self.raw, scope, sources, scope["age_reference_date"], quarantine_source_issues=True)


def read_database(path):
    return closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True))


def fingerprint(scope, sources):
    return sha256(canonical_json({
        "version": PIPELINE_VERSION,
        "scope": scope,
        "source_sha256": [source["sha256"] for source in sources],
    }).encode("utf-8")).hexdigest()


def available_manifest(root):
    path = root / "catalog_manifest.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def validate_catalog(root):
    manifest = available_manifest(root)
    if (manifest.get("version") != CATALOG_VERSION or not manifest.get("scopes")
            or set(manifest.get("exports", ())) != {"catalog.sqlite", "player_profiles.csv"}):
        raise ValueError("Incomplete multi-league catalog")
    for name, sha256 in manifest["exports"].items():
        if digest(root / name, "sha256") != sha256:
            raise ValueError(f"Multi-league catalog checksum mismatch: {name}")
    return manifest


def partition(adapter, root, code, scope, sources):
    run = fingerprint(scope, sources)
    path = root / "partitions" / f"{code}-{run[:16]}.sqlite"
    receipt = path.with_suffix(".json")
    if receipt.is_file() and path.is_file():
        recorded = json.loads(receipt.read_text(encoding="utf-8"))
        if recorded["run_id"] == run and digest(path, "sha256") == recorded["sha256"]:
            return recorded, True
    started = perf_counter()
    metadata = adapter.build_partition(path, scope, sources)
    recorded = {
        "run_id": run,
        "competition": scope,
        "quality": metadata["quality"],
        "partition": path.relative_to(root).as_posix(),
        "sha256": digest(path, "sha256"),
        "bytes": path.stat().st_size,
    }
    receipt.write_text(canonical_json(recorded), encoding="utf-8")
    print(f"{code}: validated in {perf_counter() - started:.2f}s", flush=True)
    return recorded, False


def index_partition(db, root, code, metadata, provider):
    scope = metadata["competition"]
    competition, season = scope["competition_id"], scope["season_id"]
    db.execute("INSERT OR IGNORE INTO competition VALUES (?,?,?,?)", (provider, competition, scope["name"], scope["country"]))
    db.execute("INSERT OR IGNORE INTO season VALUES (?,?,?)", (provider, season, scope["season"]))
    db.execute("INSERT INTO competition_season VALUES (?,?,?,?,?,?)",
        (code, provider, competition, season, scope["age_reference_date"], metadata["partition"]))
    with read_database(root / metadata["partition"]) as source:
        db.executemany("INSERT OR IGNORE INTO player_identity VALUES (?,?,?)",
            ((provider, key, name) for key, name in source.execute("SELECT player_id,name FROM player")))
        db.executemany("INSERT OR IGNORE INTO team_identity VALUES (?,?,?)",
            ((provider, key, name) for key, name in source.execute("SELECT team_id,name FROM team")))
        rows = query(source, """
            WITH bounds AS (
              SELECT p.player_id, p.team_id, min(m.match_date_utc) first_appearance_utc,
                     max(m.match_date_utc) last_appearance_utc
              FROM playing_time p JOIN match m USING(match_id)
              WHERE p.valid=1 AND p.participated=1 GROUP BY p.player_id,p.team_id
            )
            SELECT s.*,p.first_appearance_utc,p.last_appearance_utc
            FROM player_season_stats s JOIN bounds p USING(player_id,team_id)
            ORDER BY s.team_id,s.player_id
        """)
    for row in rows:
        row.update(spell_id=spell_id(row), scope=code, competition=scope["name"], season=scope["season"])
    db.executemany("INSERT INTO player_club_spell VALUES (?,?,?,?,?,?,?,?,?)", (
        (r["spell_id"], code, provider, r["player_id"], r["team_id"], r["position_group"],
         r["minutes"], r["first_appearance_utc"], r["last_appearance_utc"]) for r in rows
    ))
    quality = metadata["quality"]
    db.execute("INSERT INTO coverage VALUES (?,?,?,?,?)",
        (code, quality["matches"], quality["events"], len(rows), quality["team_matches_quarantined"]))
    return rows


def build(adapter: ProviderAdapter, root, selected="all", offline=False):
    configured = adapter.discover()
    if not configured or any(not re.fullmatch(r"[a-z0-9-]{1,48}", code) for code in configured):
        raise ValueError("Invalid competition-season configuration keys")
    if selected != "all" and selected not in configured:
        raise ValueError(f"Unknown competition: {selected}")
    root.mkdir(parents=True, exist_ok=True)
    sources = adapter.acquire_sources(offline)
    previous = available_manifest(root)
    receipts = previous.get("scopes", {}).copy()
    reused = True
    for code, scope in configured.items():
        if selected in ("all", code):
            receipt, cached = partition(adapter, root, code, scope, sources)
            receipts[code] = receipt
            reused &= cached
    if any(not (root / record["partition"]).is_file() for record in receipts.values()):
        raise ValueError("Cached fact partitions are missing. Run the full import before updating an individual competition.")
    if reused and receipts == previous.get("scopes"):
        try:
            return validate_catalog(root)
        except (ValueError, OSError):
            pass
    started = perf_counter()
    with tempfile.TemporaryDirectory(dir=root) as temporary:
        staged = Path(temporary)
        with closing(sqlite3.connect(staged / "catalog.sqlite")) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript(CATALOG_SCHEMA)
            db.execute("INSERT INTO provider VALUES (?,?)", (adapter.provider_id, adapter.licence))
            db.executemany("INSERT INTO source_file VALUES (?,?,?,?,?)",
                ((adapter.provider_id, s["doi"], s["sha256"], s["url"], s["license"]) for s in sources))
            profiles = []
            for code, metadata in sorted(receipts.items()):
                profiles.extend(index_partition(db, root, code, metadata, adapter.provider_id))
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or db.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("Invalid relational catalog")
        write_csv(staged / "player_profiles.csv", profiles)
        manifest = {
            "version": CATALOG_VERSION, "provider": adapter.provider_id, "licence": adapter.licence,
            "scopes": receipts,
            "exports": {name: digest(staged / name, "sha256") for name in ("catalog.sqlite", "player_profiles.csv")},
        }
        (staged / "catalog_manifest.json").write_text(canonical_json(manifest), encoding="utf-8", newline="\n")
        for name in (*manifest["exports"], "catalog_manifest.json"):
            (staged / name).replace(root / name)
    print(f"Catalog and profiles exported in {perf_counter() - started:.2f}s", flush=True)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--competition", default="all")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--output", type=Path, default=DEFAULT_CATALOG)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    manifest = build(WyscoutAdapter(args.config, args.raw), args.output, args.competition, args.offline)
    for code, item in manifest["scopes"].items():
        quality = item["quality"]
        print(f"{code}: {quality['matches']} matches, {quality['events']} events, "
              f"{quality['player_season_spells']} profiles, {quality['team_matches_quarantined']} quarantined team-matches")


if __name__ == "__main__":
    main()

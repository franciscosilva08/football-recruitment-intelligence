"""Import one Wyscout competition into a validated relational snapshot."""

from collections import Counter
import json
import math
from pathlib import Path
import re
import sqlite3
from zipfile import ZipFile

from .playing_time import build_playing_time
from .metrics import build_metrics


SCHEMA = """
CREATE TABLE team (team_id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE player (player_id INTEGER PRIMARY KEY, name TEXT, birth_date TEXT,
    position_group TEXT, nationality TEXT, preferred_foot TEXT,
    metadata_available INTEGER NOT NULL CHECK(metadata_available IN (0,1)));
CREATE TABLE match (match_id INTEGER PRIMARY KEY, competition_id INTEGER NOT NULL,
    season_id INTEGER NOT NULL, match_date_utc TEXT NOT NULL, gameweek INTEGER NOT NULL);
CREATE TABLE match_team (match_id INTEGER REFERENCES match, team_id INTEGER REFERENCES team,
    side TEXT NOT NULL CHECK(side IN ('home','away')), goals INTEGER NOT NULL CHECK(goals >= 0),
    PRIMARY KEY(match_id,team_id), UNIQUE(match_id,side));
CREATE TABLE roster (match_id INTEGER, team_id INTEGER, player_id INTEGER REFERENCES player,
    starter INTEGER NOT NULL CHECK(starter IN (0,1)), red_card_minute INTEGER,
    PRIMARY KEY(match_id,team_id,player_id), UNIQUE(match_id,player_id),
    FOREIGN KEY(match_id,team_id) REFERENCES match_team);
CREATE TABLE substitution (match_id INTEGER, team_id INTEGER, player_in INTEGER, player_out INTEGER,
    minute INTEGER NOT NULL CHECK(minute >= 0), PRIMARY KEY(match_id,team_id,player_in),
    FOREIGN KEY(match_id,team_id,player_in) REFERENCES roster,
    FOREIGN KEY(match_id,team_id,player_out) REFERENCES roster);
CREATE TABLE event (event_id INTEGER PRIMARY KEY, match_id INTEGER NOT NULL, team_id INTEGER NOT NULL,
    player_id INTEGER, period TEXT NOT NULL CHECK(period IN ('1H','2H')),
    second REAL NOT NULL CHECK(second >= 0), event_type INTEGER NOT NULL, event_name TEXT NOT NULL,
    subtype INTEGER, subtype_name TEXT, start_x REAL, start_y REAL, end_x REAL, end_y REAL,
    tags_json TEXT NOT NULL,
    FOREIGN KEY(match_id,team_id) REFERENCES match_team,
    FOREIGN KEY(match_id,team_id,player_id) REFERENCES roster);
CREATE TABLE provenance (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


def read_member(path: Path, member: str) -> list[dict]:
    with ZipFile(path) as archive, archive.open(member) as stream:
        return json.load(stream)


def unique_index(rows: list[dict], key: str) -> dict:
    result = {}
    for row in rows:
        identifier = row[key]
        if identifier in result:
            raise ValueError(f"Duplicate {key}: {identifier}")
        result[identifier] = row
    return result


def display_name(name: str | None) -> str | None:
    """Normalize literal Unicode escapes observed in the source player names."""
    if name is None:
        return None
    return re.sub(r"\\u([0-9a-fA-F]{4})", lambda match: chr(int(match.group(1), 16)), name)


def validate_fixtures(matches: list[dict], competition: dict) -> dict:
    """Verify distinct and balanced directed fixtures for a double round robin."""
    unique_index(matches, "wyId")
    fixtures = Counter()
    games_per_team = Counter()
    for match in matches:
        if (match["competitionId"], match["seasonId"]) != (competition["competition_id"], competition["season_id"]):
            raise ValueError("Unexpected competition or season")
        if match["status"] != "Played" or match["duration"] != "Regular":
            raise ValueError(f"Unexpected match status or duration: {match['wyId']}")
        sides = {team["side"]: team["teamId"] for team in match["teamsData"].values()}
        if len(match["teamsData"]) != 2 or set(sides) != {"home", "away"} or sides["home"] == sides["away"]:
            raise ValueError(f"Invalid fixture: {match['wyId']}")
        fixtures[sides["home"], sides["away"]] += 1
        games_per_team.update(sides.values())
    teams = set(games_per_team)
    expected_pairs = {(home, away) for home in teams for away in teams if home != away}
    if (len(matches) != competition["matches"] or len(teams) != competition["teams"]
            or set(fixtures) != expected_pairs or any(count != 1 for count in fixtures.values())
            or any(count != competition["matches_per_team"] for count in games_per_team.values())):
        raise ValueError("Incomplete or duplicated double-round-robin fixture coverage")
    return {"matches": len(matches), "teams": len(teams), "matches_per_team": competition["matches_per_team"]}


def event_row(event: dict, source_issues=None) -> tuple:
    second = event["eventSec"]
    if not isinstance(second, (int, float)) or not math.isfinite(second) or second < 0:
        raise ValueError(f"Invalid event timestamp: {event['id']}")
    positions = event["positions"]
    if len(positions) not in (1, 2):
        raise ValueError(f"Unexpected positions: {event['id']}")
    coordinates = []
    for point in positions:
        pair = [point[axis] for axis in ("x", "y")]
        if any(not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 100 for value in pair):
            if source_issues is None:
                raise ValueError(f"Invalid event coordinates: {event['id']}")
            source_issues.append((event["matchId"], event["teamId"], "invalid_event_coordinates",
                                  f"event={event['id']}; point={point}"))
            pair = [None, None]
        coordinates.extend(pair)
    if len(coordinates) == 2:
        coordinates.extend([None, None])
    return (event["id"], event["matchId"], event["teamId"], event["playerId"] or None,
            event["matchPeriod"], second, event["eventId"], event["eventName"],
            event["subEventId"] or None, event["subEventName"] or None, *coordinates,
            json.dumps([tag["id"] for tag in event["tags"]], separators=(",", ":")))


def load_snapshot(connection: sqlite3.Connection, raw_dir: Path, competition: dict, source_issues=None) -> dict:
    country = competition["country"]
    matches = read_member(raw_dir / "matches.zip", f"matches_{country}.json")
    audit = validate_fixtures(matches, competition)
    if source_issues is not None and max(match["dateutc"][:10] for match in matches) != competition["age_reference_date"]:
        raise ValueError(f"Age reference date does not match the final fixture: {country}")
    players = unique_index(json.loads((raw_dir / "players.json").read_text(encoding="utf-8")), "wyId")
    teams = unique_index(json.loads((raw_dir / "teams.json").read_text(encoding="utf-8")), "wyId")
    team_ids = {team["teamId"] for match in matches for team in match["teamsData"].values()}
    roster_rows = []
    substitution_rows = []
    for match in matches:
        for team in match["teamsData"].values():
            formation = team["formation"]
            roster_ids = set()
            if len(formation["lineup"]) != 11:
                raise ValueError(f"Incomplete starting lineup: {match['wyId']}")
            for kind in ("lineup", "bench"):
                for player in formation[kind]:
                    roster_ids.add(player["playerId"])
                    red_card = int(player["redCards"] or 0)
                    roster_rows.append((match["wyId"], team["teamId"], player["playerId"],
                                        int(kind == "lineup"), red_card or None))
            substitutions = formation["substitutions"]
            if substitutions == "null" and source_issues is not None:
                # The archive does not distinguish an absent record from no changes.
                source_issues.append((match["wyId"], team["teamId"], "unavailable_substitutions", "Source supplied a string null"))
                substitutions = []
            if not isinstance(substitutions, list):
                raise ValueError(f"Invalid substitution record: {match['wyId']}")
            for sub in substitutions:
                if source_issues is not None and not {sub["playerIn"], sub["playerOut"]} <= roster_ids:
                    source_issues.append((match["wyId"], team["teamId"], "unlinked_substitution",
                                          f"in={sub['playerIn']}; out={sub['playerOut']}; minute={sub['minute']}"))
                    continue
                substitution_rows.append((match["wyId"], team["teamId"], sub["playerIn"], sub["playerOut"], sub["minute"]))
    player_ids = {row[2] for row in roster_rows}
    missing = player_ids - players.keys()
    player_rows = []
    for player_id in sorted(player_ids):
        player = players.get(player_id, {})
        player_rows.append((player_id, display_name(player.get("shortName")), player.get("birthDate") or None,
                            player.get("role", {}).get("code3"), player.get("passportArea", {}).get("name"),
                            player.get("foot"), int(player_id not in missing)))
    connection.executemany("INSERT INTO team VALUES (?,?)", [(i, display_name(teams[i]["name"])) for i in sorted(team_ids)])
    connection.executemany("INSERT INTO player VALUES (?,?,?,?,?,?,?)", player_rows)
    connection.executemany("INSERT INTO match VALUES (?,?,?,?,?)", [(m["wyId"], m["competitionId"], m["seasonId"], m["dateutc"], m["gameweek"]) for m in matches])
    connection.executemany("INSERT INTO match_team VALUES (?,?,?,?)", [(m["wyId"], t["teamId"], t["side"], t["score"]) for m in matches for t in m["teamsData"].values()])
    connection.executemany("INSERT INTO roster VALUES (?,?,?,?,?)", roster_rows)
    connection.executemany("INSERT INTO substitution VALUES (?,?,?,?,?)", substitution_rows)
    events = read_member(raw_dir / "events.zip", f"events_{country}.json")
    event_counts = Counter((event["matchId"], event["matchPeriod"]) for event in events)
    expected_periods = {(match["wyId"], period) for match in matches for period in ("1H", "2H")}
    if set(event_counts) != expected_periods:
        raise ValueError("Missing or unexpected match/period in event archive")
    expected_events = competition.get("events")
    if expected_events is not None and len(events) != expected_events:
        raise ValueError(f"Unexpected event count for {country}")
    connection.executemany("INSERT INTO event VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           (event_row(event, source_issues) for event in events))
    connection.execute("CREATE INDEX event_player_match ON event(player_id,match_id)")
    connection.execute("CREATE INDEX event_match_team ON event(match_id,team_id)")
    audit.update({
        "players_on_rosters": len(player_ids), "player_metadata_missing": sorted(missing),
        "roster_rows": len(roster_rows), "substitution_rows": len(substitution_rows),
        "events": len(events), "matches_with_both_periods": len(matches),
        "events_without_player_id": sum(event["playerId"] == 0 for event in events),
        "events_without_end_location": sum(len(event["positions"]) == 1 for event in events),
        "events_without_subtype": sum(not event["subEventId"] for event in events),
        "min_events_per_match_period": min(event_counts.values()),
        "max_events_per_match_period": max(event_counts.values()),
        "missing_metadata_players_with_events": connection.execute(
            "SELECT COUNT(DISTINCT e.player_id) FROM event e JOIN player p USING(player_id) WHERE p.metadata_available=0"
        ).fetchone()[0],
        "missing_birth_dates_known_players": connection.execute(
            "SELECT COUNT(*) FROM player WHERE metadata_available=1 AND birth_date IS NULL"
        ).fetchone()[0],
        "foreign_key_violations": len(connection.execute("PRAGMA foreign_key_check").fetchall()),
    })
    if audit["foreign_key_violations"]:
        raise ValueError("Foreign-key validation failed")
    return audit


def build_database(path: Path, raw_dir: Path, competition: dict, manifest: list[dict], reference_date: str | None = None, *, quarantine_source_issues=False) -> dict:
    """Publish the database only after all imports and integrity checks succeed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".sqlite.part")
    temporary.unlink(missing_ok=True)
    try:
        connection = sqlite3.connect(temporary)
        try:
            connection.execute("PRAGMA foreign_keys=ON")
            connection.executescript(SCHEMA)
            source_issues = [] if quarantine_source_issues else None
            audit = load_snapshot(connection, raw_dir, competition, source_issues)
            exposure = build_playing_time(connection, source_issues or ())
            audit.update(exposure)
            if reference_date is not None:
                audit.update(build_metrics(connection, reference_date))
            metadata = {"competition": competition, "files": manifest, "quality": audit}
            connection.executemany("INSERT INTO provenance VALUES (?,?)", [(key, json.dumps(value, sort_keys=True)) for key, value in metadata.items()])
            if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("SQLite integrity check failed")
            connection.commit()
        finally:
            connection.close()
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    return metadata

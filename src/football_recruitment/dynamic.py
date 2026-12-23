"""Deterministic, bounded recruitment scenarios over a verified analytical snapshot."""

import argparse
import csv
from collections import Counter
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
import hashlib
import json
import re
from math import fsum, isfinite, sqrt
from pathlib import Path
import shutil
import tempfile

from .similarity import normalized_weights, percentiles, spell_id

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = ROOT / "data/processed/wyscout-spain-2017-18"
DEFAULT_OUTPUT = DEFAULT_SOURCE.with_name(DEFAULT_SOURCE.name + "-dynamic")
FEATURES = {
    "progressive_completed_passes_90": "Progression proxy /90",
    "chance_creating_actions_90": "Chance creation /90",
    "shots_90": "Shots /90",
    "interception_tags_90": "Interception tags /90",
    "ground_duel_win_pct": "Ground duel win %",
    "passes_90": "Passes /90",
    "pass_accuracy_pct": "Pass accuracy %",
    "goals_90": "Goals /90",
}
GROUPS = ("MID", "DEF", "FWD")
THRESHOLDS = (600, 900, 1200)
# Feature order follows FEATURES. Values are exploratory priorities in each nominal group.
BALANCED = {"MID": (20, 20, 10, 15, 15, 10, 10, 0),
            "DEF": (15, 5, 0, 30, 25, 10, 15, 0),
            "FWD": (10, 20, 25, 5, 10, 5, 5, 20)}
PRESETS = {
    "Progression": (55, 10, 5, 5, 5, 10, 10, 0),
    "Chance creation": (15, 55, 10, 5, 5, 5, 5, 0),
    "Defensive contribution": (10, 0, 0, 50, 30, 5, 5, 0),
    "Passing and distribution": (20, 10, 0, 5, 5, 30, 30, 0),
    "Goal threat": (5, 15, 35, 0, 5, 0, 5, 35),
}
ORIGINAL = "Original V1.0"
POSITION_DEFAULT = "Position default"
AUTO_PEER = "__best__"
AUTO_PEER_LABEL = "Automatic (best eligible)"
BASE_FILES = ("player_season_stats", "player_match_stats", "players", "teams", "matches",
              "analysis_run", "quality", "exposure_issues")

BASELINE_EXPORTS = frozenset(f"{name}.csv" for name in (*BASE_FILES, "comparisons", "contributions",
    "sensitivity_ranks", "sensitivity_summary", "shortlist")) | {"recruitment_report.md"}
DYNAMIC_EXPORTS = frozenset(f"{name}.csv" for name in (*BASE_FILES, "pair_scores", "cohorts", "feature_values",
    "weights", "features", "spell_selectors", "peer_selectors", "strategies", "cohort_minimum", "age_minimum",
    "age_maximum", "candidate_minimum", "score_minimum", "top_count", "club_policy")) | {"source_manifest.json"}


def canonical_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"


def rank_units(ranks, size):
    """Recover integer twice-average ranks from the cohort percentiles."""
    return {f: {key: round(value * size / 50) for key, value in values.items()} for f, values in ranks.items()}


def canonical_similarity(units, reference, candidate, weight_units, size):
    """Canonical 12-decimal representation of the exact preset distance."""
    squared = sum(weight * (units[f][candidate] - units[f][reference]) ** 2 for f, weight in weight_units.items())
    with localcontext() as context:
        context.prec = 40
        context.rounding = ROUND_HALF_EVEN
        return format(Decimal(100) - Decimal(5) * Decimal(squared).sqrt() / Decimal(size), ".12f")


def strategies(group):
    """Use recorded positions; goal-threat emphasis is restricted to MID/FWD."""
    if group not in GROUPS:
        return {}
    definitions = {"Balanced": BALANCED[group], **PRESETS}
    if group == "DEF":
        del definitions["Goal threat"]
    if group == "MID":
        definitions[ORIGINAL] = (30, 25, 15, 15, 15, 0, 0, 0)
    return {name: {f: w for f, w in normalized_weights(dict(zip(FEATURES, values))).items() if w > 0}
            for name, values in definitions.items()}


def cohort(rows, group, minimum):
    if group not in GROUPS or minimum not in THRESHOLDS:
        raise ValueError("Unsupported position or cohort minimum")
    positional = [row for row in rows if row["position_group"] == group
                  and type(row.get("minutes")) is int and row["minutes"] >= minimum]
    required = set().union(*(weights.keys() for weights in strategies(group).values()))
    complete = {spell_id(row): row for row in positional
                if all(row.get(f) is not None and isfinite(row[f]) for f in required)}
    if len(complete) != sum(all(row.get(f) is not None and isfinite(row[f]) for f in required) for row in positional):
        raise ValueError("Duplicate player-season spell")
    ranks = {f: percentiles({key: row[f] for key, row in complete.items()}) for f in sorted(required)}
    return complete, ranks, len(positional) - len(complete)


def score(ranks, reference, candidate, weights):
    return 100 - sqrt(fsum(weight * (ranks[f][candidate] - ranks[f][reference]) ** 2
                          for f, weight in weights.items()))


def pairs(by_id, ranks, reference, weights):
    if reference not in by_id or len(by_id) < 2:
        return []
    ordered = sorted(((key, score(ranks, reference, key, weights)) for key in by_id),
                     key=lambda item: (-item[1], by_id[item[0]]["player_id"], by_id[item[0]]["team_id"]))
    return [{"candidate_spell_id": key, "candidate_player_id": by_id[key]["player_id"],
             "candidate_team_id": by_id[key]["team_id"], "candidate_age": by_id[key]["age"],
             "candidate_minutes": by_id[key]["minutes"], "similarity": value, "pair_order": index}
            for index, (key, value) in enumerate(ordered, 1)]


def shortlist(pair_rows, reference, minimum_age=16, maximum_age=23, minimum_minutes=900,
              minimum_score=0, exclude_club=True, clubs=None, top_k=None):
    """Reference implementation of the eligibility predicates used by the report."""
    filtered = [row for row in pair_rows if row["candidate_player_id"] != reference["player_id"]
                and row["candidate_age"] is not None and minimum_age <= row["candidate_age"] <= maximum_age
                and row["candidate_minutes"] >= minimum_minutes and row["similarity"] >= minimum_score
                and (not exclude_club or row["candidate_team_id"] != reference["team_id"])
                and (clubs is None or row["candidate_team_id"] in clubs)]
    return [{**row, "rank": rank} for rank, row in enumerate(filtered[:top_k], 1)]


def read_profiles(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        for field in ("competition_id", "season_id", "team_id", "player_id", "minutes", "age"):
            row[field] = int(row[field]) if row[field] else None
        for field in FEATURES:
            row[field] = float(row[field]) if row[field] else None
        if spell_id(row) != row["spell_id"]:
            raise ValueError("Inconsistent spell identifier")
    if len({spell_id(row) for row in rows}) != len(rows):
        raise ValueError("Duplicate player-season spell")
    if len({(row["competition_id"], row["season_id"]) for row in rows}) != 1:
        raise ValueError("Dynamic scenarios require a single competition-season snapshot")
    return rows


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _load_manifest(path, expected, run_field):
    def invalid_constant(value):
        raise ValueError(f"Invalid JSON constant: {value}")
    manifest = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique_object,
                          parse_constant=invalid_constant)
    if not isinstance(manifest, dict) or not isinstance(manifest.get("exports_sha256"), dict):
        raise ValueError("Invalid analytical manifest structure")
    hashes = manifest["exports_sha256"]
    if set(hashes) != expected:
        raise ValueError(f"Invalid analytical export inventory: missing {sorted(expected - hashes.keys())}; unexpected {sorted(hashes.keys() - expected)}")
    if any(not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None for value in hashes.values()):
        raise ValueError("Invalid analytical export hash")
    run = manifest.get(run_field)
    comp = manifest.get("competition")
    if not isinstance(run, str) or re.fullmatch(r"[0-9a-f]{20}", run) is None or not isinstance(comp, dict):
        raise ValueError("Invalid analytical run provenance")
    if any(not isinstance(comp.get(k), int) or type(comp[k]) is bool or comp[k] <= 0 for k in ("competition_id", "season_id")) or not isinstance(comp.get("season"), str) or not comp["season"]:
        raise ValueError("Invalid competition-season provenance")
    if run_field == "run_id":
        config = manifest.get("config")
        hashes = manifest.get("source_sha256")
        version = manifest.get("methodology_version")
        if not isinstance(config, dict) or not isinstance(version, str) or not version or not isinstance(hashes, list) or len(hashes) != 4 or any(not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None for value in hashes):
            raise ValueError("Invalid baseline manifest provenance")
        if any(type(config.get(field)) is not int or config[field] <= 0 for field in ("benchmark_team_id", "benchmark_player_id")):
            raise ValueError("Invalid benchmark provenance")
        benchmark = f'{comp["competition_id"]}-{comp["season_id"]}-{config["benchmark_team_id"]}-{config["benchmark_player_id"]}'
        identity = {"methodology_version": version, "competition": comp, "analysis": config, "source_sha256": hashes}
        expected_run = hashlib.sha256(json.dumps(identity, sort_keys=True, allow_nan=False).encode()).hexdigest()[:20]
        if benchmark != manifest.get("benchmark_spell_id") or run != expected_run:
            raise ValueError("Baseline run identity mismatch")
        cohort_size, candidates = manifest.get("cohort_size"), manifest.get("candidate_count")
        if type(cohort_size) is not int or type(candidates) is not int or cohort_size < 2 or not 0 <= candidates <= cohort_size:
            raise ValueError("Invalid baseline cohort counts")
    return manifest


def verify(source, manifest_name="analysis_manifest.json"):
    if manifest_name == "analysis_manifest.json":
        manifest = _load_manifest(source / manifest_name, BASELINE_EXPORTS, "run_id")
    elif manifest_name == "dynamic_manifest.json":
        manifest = _load_manifest(source / manifest_name, DYNAMIC_EXPORTS, "source_run_id")
    else:
        raise ValueError("Unsupported analytical manifest")
    for name, expected in manifest["exports_sha256"].items():
        path = source / name
        if not path.is_file() or digest(path) != expected:
            raise ValueError(f"Missing or inconsistent Power BI export: {name}")
    if manifest_name == "dynamic_manifest.json":
        baseline = _load_manifest(source / "source_manifest.json", BASELINE_EXPORTS, "run_id")
        if baseline["run_id"] != manifest["source_run_id"] or baseline["competition"] != manifest["competition"]:
            raise ValueError("Dynamic source provenance mismatch")
        if any(baseline["exports_sha256"][f"{name}.csv"] != manifest["exports_sha256"][f"{name}.csv"] for name in BASE_FILES):
            raise ValueError("Dynamic baseline export mismatch")
        with (source / "cohorts.csv").open(encoding="utf-8", newline="") as handle:
            cohort_rows = list(csv.DictReader(handle))
        expected_cohorts = {f"{group}|{minimum}" for group in GROUPS for minimum in THRESHOLDS}
        sizes = {row["cohort_key"]: int(row["cohort_size"]) for row in cohort_rows}
        if set(sizes) != expected_cohorts or len(cohort_rows) != len(sizes) or any(size < 0 for size in sizes.values()):
            raise ValueError("Invalid cohort inventory")
        counts = {f"{key}|{name}": size ** 2 for key, size in sizes.items() if size >= 2
                  for name in strategies(key.split("|")[0])}
        declared = manifest.get("scenario_pair_counts")
        if not isinstance(declared, dict) or any(type(value) is not int for value in declared.values()) or counts != declared:
            raise ValueError("Invalid scenario pair counts")
        with (source / "pair_scores.csv").open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames or "scenario_key" not in reader.fieldnames:
                raise ValueError("Invalid pair score header")
            observed = Counter(row["scenario_key"] for row in reader)
        if dict(observed) != counts:
            raise ValueError("Pair score inventory does not match the scenario counts")
    return manifest


def write_rows(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def export(source, output):
    manifest = verify(source)
    rows = read_profiles(source / "player_season_stats.csv")
    if source.resolve() == output.resolve():
        raise ValueError("Dynamic export must have a separate destination")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp)
        for name in BASE_FILES:
            shutil.copyfile(source / f"{name}.csv", stage / f"{name}.csv")
        (stage / "source_manifest.json").write_text(canonical_json(manifest), encoding="utf-8", newline="\n")
        summaries, values, weight_rows = [], [], []
        counts = {}
        eligible_keys = set()
        pair_fields = ["scenario_key", "reference_spell_id", "candidate_spell_id", "candidate_player_id",
                       "candidate_team_id", "candidate_age", "candidate_minutes", "similarity", "pair_order"]
        with (stage / "pair_scores.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=pair_fields, lineterminator="\n")
            writer.writeheader()
            for group in GROUPS:
                for name, weights in strategies(group).items():
                    for feature, weight in weights.items():
                        weight_rows.append(dict(strategy_key=f"{group}|{name}", feature=feature, weight=weight))
                for minimum in THRESHOLDS:
                    key = f"{group}|{minimum}"
                    by_id, ranks, incomplete = cohort(rows, group, minimum)
                    summaries.append(dict(cohort_key=key, cohort_size=len(by_id), incomplete_spells=incomplete))
                    if len(by_id) < 2:
                        continue
                    if minimum == min(THRESHOLDS):
                        eligible_keys.update(by_id)
                    for feature, percent in ranks.items():
                        for spell in sorted(by_id):
                            values.append(dict(cohort_key=key, spell_id=spell, feature=feature,
                                               value=by_id[spell][feature], percentile=percent[spell]))
                    units = rank_units(ranks, len(by_id))
                    for name, weights in strategies(group).items():
                        weight_units = {f: round(weight * 100) for f, weight in weights.items()}
                        scenario = f"{key}|{name}"
                        counts[scenario] = len(by_id) ** 2
                        for reference in sorted(by_id):
                            # Keep reviewed ordering at full binary precision. Canonicalize only the exported score.
                            for pair in pairs(by_id, ranks, reference, weights):
                                pair["similarity"] = canonical_similarity(units, reference, pair["candidate_spell_id"], weight_units, len(by_id))
                                writer.writerow({"scenario_key": scenario, "reference_spell_id": reference, **pair})
        season = manifest["competition"]["season"]
        selectors = []
        labels = Counter((row["player_name"], row["team_name"], row["position_group"], row["minutes"]) for row in rows)
        for row in sorted(rows, key=spell_id):
            key = spell_id(row)
            status = "Available" if key in eligible_keys else ("Unsupported position" if row["position_group"] not in GROUPS else "Insufficient exposure or features")
            identity = (row["player_name"], row["team_name"], row["position_group"], row["minutes"])
            disambiguation = f' [{row["player_id"]}]' if labels[identity] > 1 else ""
            selectors.append(dict(spell_id=key, player_id=row["player_id"], team_id=row["team_id"],
                                  player_name=row["player_name"], team_name=row["team_name"], position_group=row["position_group"],
                                  age=row["age"], minutes=row["minutes"], status=status,
                                  selector_label=f'{row["player_name"]} | {row["team_name"]} | {row["position_group"]} | {season} | {row["minutes"]} min' + disambiguation + (f" | {status}" if status != "Available" else "")))
        write_rows(stage / "spell_selectors.csv", list(selectors[0]), selectors)
        automatic = {field: None for field in selectors[0]}
        automatic.update(spell_id=AUTO_PEER, selector_label=AUTO_PEER_LABEL, status="Automatic")
        write_rows(stage / "peer_selectors.csv", list(selectors[0]), [automatic, *selectors])
        write_rows(stage / "cohorts.csv", ["cohort_key", "cohort_size", "incomplete_spells"], summaries)
        write_rows(stage / "feature_values.csv", ["cohort_key", "spell_id", "feature", "value", "percentile"], values)
        write_rows(stage / "weights.csv", ["strategy_key", "feature", "weight"], weight_rows)
        write_rows(stage / "features.csv", ["feature", "feature_label"], (dict(feature=f, feature_label=label) for f, label in FEATURES.items()))
        for file, field, options in (
            ("strategies", "strategy", [POSITION_DEFAULT, ORIGINAL, "Balanced", *PRESETS]),
            ("cohort_minimum", "minimum", THRESHOLDS),
            ("age_minimum", "minimum", range(14, 61)),
            ("age_maximum", "maximum", range(14, 61)),
            ("candidate_minimum", "minimum", range(0, 3601, 100)),
            ("score_minimum", "minimum", range(0, 101, 5)),
            ("top_count", "count", (5, 10, 15, 20, 30, 50, 100)),
            ("club_policy", "policy", ("Exclude reference club", "Include reference club")),
        ):
            write_rows(stage / f"{file}.csv", [field], ({field: option} for option in options))
        result = {"source_run_id": manifest["run_id"], "competition": manifest["competition"],
                  "scenario_pair_counts": counts, "exports_sha256": {p.name: digest(p) for p in sorted(stage.iterdir())}}
        (stage / "dynamic_manifest.json").write_text(canonical_json(result), encoding="utf-8", newline="\n")
        output.mkdir(exist_ok=True)
        # Publish manifest last; an interrupted export fails checksum verification on refresh.
        for path in sorted(stage.iterdir(), key=lambda p: p.name == "dynamic_manifest.json"):
            path.replace(output / path.name)
    print(f"Dynamic scenarios: {len(counts)}; ordered pairs: {sum(counts.values()):,}")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    export(args.source, args.output)


if __name__ == "__main__":
    main()

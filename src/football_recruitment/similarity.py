"""Configurable weighted percentile-distance screening and sensitivity analysis."""

from collections import defaultdict
import json
from math import fsum, isfinite, sqrt

from .metrics import FEATURES


def spell_id(row: dict) -> str:
    return "-".join(str(row[key]) for key in ("competition_id", "season_id", "team_id", "player_id"))


def normalized_weights(weights: dict) -> dict:
    if not weights or not all(key in FEATURES for key in weights):
        raise ValueError("Select supported performance features")
    if any(not isinstance(value, (float, int)) or not isfinite(value) or value < 0 for value in weights.values()):
        raise ValueError("Feature weights must be finite and nonnegative")
    total = fsum(weights.values())
    if total <= 0 or not isfinite(total):
        raise ValueError("Positive total feature weight required")
    return {key: value/total for key, value in weights.items()}


def percentiles(values: dict) -> dict:
    """Average ranks, expressed as 100 * rank / population size."""
    groups = defaultdict(list)
    for key, value in values.items():
        groups[value].append(key)
    ranks = {}
    processed = 0
    for value, keys in sorted(groups.items()):
        rank = processed + (len(keys)+1)/2
        for key in keys:
            ranks[key] = 100 * rank / len(values)
        processed += len(keys)
    return ranks


def validate_config(config: dict, team_ids: set) -> None:
    normalized_weights(config["weights"])
    for key in ("minimum_minutes", "top_k", "benchmark_player_id", "benchmark_team_id"):
        if type(config[key]) is not int or config[key] <= 0:
            raise ValueError(f"{key} must be a positive integer")
    for key in ("minimum_age", "maximum_age"):
        if type(config[key]) is not int or not 14 <= config[key] <= 60:
            raise ValueError(f"Invalid {key}")
    if config["minimum_age"] > config["maximum_age"]:
        raise ValueError("Minimum age cannot exceed maximum age")
    if config["position_group"] not in ("MID", "DEF", "FWD"):
        raise ValueError("Choose a nominal outfield position group")
    if type(config["exclude_benchmark_club"]) is not bool:
        raise ValueError("exclude_benchmark_club must be boolean")
    for key in ("include_team_ids", "exclude_team_ids"):
        if not isinstance(config[key], list) or set(config[key]) - team_ids:
            raise ValueError(f"Unknown club IDs in {key}")
    if config["benchmark_team_id"] not in team_ids:
        raise ValueError("Unknown benchmark club")
    for value in config.get("alternative_minimum_minutes", []):
        if type(value) is not int or value <= 0:
            raise ValueError("Alternative exposure thresholds must be positive integers")


def compare(rows: list[dict], config: dict, weights: dict, minimum_minutes: int,
            required_features: tuple[str, ...] | None = None) -> tuple[list[dict], list[dict], dict]:
    weights = normalized_weights(weights)
    features = [feature for feature, weight in weights.items() if weight > 0]
    # Weight-only scenarios retain the baseline complete-case cohort. Exposure
    # scenarios may change the cohort, but use the same required features.
    complete_features = required_features if required_features is not None else features
    positional = [row for row in rows if row["position_group"] == config["position_group"] and row["minutes"] >= minimum_minutes]
    cohort = [row for row in positional if all(row.get(f) is not None and isfinite(row[f]) for f in complete_features)]
    by_id = {spell_id(row): row for row in cohort}
    if len(by_id) != len(cohort):
        raise ValueError("Duplicate player-season spell")
    benchmarks = [key for key, row in by_id.items() if row["player_id"] == config["benchmark_player_id"] and row["team_id"] == config["benchmark_team_id"]]
    if len(benchmarks) != 1:
        raise ValueError("Benchmark must have one valid spell in the reference population")
    benchmark = benchmarks[0]
    if len(cohort) < 2:
        raise ValueError("Reference population needs at least two valid spells")
    ranks = {f: percentiles({key: row[f] for key,row in by_id.items()}) for f in features}
    comparisons, explanations = [], []
    excluded = set(config["exclude_team_ids"])
    if config["exclude_benchmark_club"]:
        excluded.add(config["benchmark_team_id"])
    included = set(config["include_team_ids"])
    for key, row in sorted(by_id.items()):
        contributions = []
        for feature in features:
            percentile = ranks[feature][key]
            reference = ranks[feature][benchmark]
            gap = percentile - reference
            contribution = weights[feature] * gap**2
            contributions.append(contribution)
            explanations.append({"spell_id": key, "feature": feature, "value": row[feature],
                "benchmark_value": by_id[benchmark][feature], "percentile": percentile,
                "benchmark_percentile": reference, "percentile_gap": gap,
                "weight": weights[feature], "squared_distance_contribution": contribution})
        reasons = []
        if row["player_id"] == config["benchmark_player_id"]:
            reasons.append("benchmark_player")
        if row["age"] is None or not config["minimum_age"] <= row["age"] <= config["maximum_age"]:
            reasons.append("age")
        if row["team_id"] in excluded or (included and row["team_id"] not in included):
            reasons.append("club")
        comparisons.append({"spell_id": key, "player_id": row["player_id"], "team_id": row["team_id"],
            "player_name": row["player_name"], "team_name": row["team_name"], "age": row["age"],
            "minutes": row["minutes"], "position_group": row["position_group"],
            "similarity": 100-sqrt(fsum(contributions)), "benchmark": key == benchmark,
            "eligible": not reasons, "exclusion_reasons": ";".join(reasons), "rank": None})
    candidates = sorted((row for row in comparisons if row["eligible"]), key=lambda r: (-r["similarity"], r["player_id"], r["team_id"]))
    for index, row in enumerate(candidates, 1):
        row["rank"] = index
    summary = {"benchmark_spell_id": benchmark, "cohort_size": len(cohort),
               "incomplete_feature_spells": len(positional)-len(cohort), "candidate_count": len(candidates),
               "minimum_minutes": minimum_minutes, "weights": weights}
    return comparisons, explanations, summary


def analyse(rows: list[dict], config: dict, team_ids: set) -> dict:
    validate_config(config, team_ids)
    weights = {feature: weight for feature, weight in normalized_weights(config["weights"]).items() if weight > 0}
    required_features = tuple(weights)
    minutes = config["minimum_minutes"]
    top_k = config["top_k"]
    comparisons, explanations, summary = compare(rows, config, weights, minutes, required_features)
    baseline = {r["spell_id"]: r["rank"] for r in comparisons if r["eligible"]}
    baseline_top = {key for key, rank in baseline.items() if rank <= top_k}
    scenarios = [("equal_weights", {f: 1 for f in weights}, minutes)]
    if len([w for w in weights.values() if w > 0]) > 1:
        scenarios.extend((f"omit_{f}", {k: (0 if k == f else v) for k,v in weights.items()}, minutes)
                         for f in weights if weights[f] > 0)
    scenarios.extend((f"minimum_{m}", weights, m) for m in sorted(set(config.get("alternative_minimum_minutes", []))) if m != minutes)
    sensitivity, shifts = [], []
    for name, scenario_weights, threshold in scenarios:
        try:
            alternative, _, details = compare(rows, config, scenario_weights, threshold, required_features)
        except ValueError as error:
            sensitivity.append({"scenario": name, "status": str(error), "minimum_minutes": threshold,
                "cohort_size": None, "candidate_count": None, "top_k_overlap": None,
                "baseline_top_k_count": len(baseline_top), "max_absolute_rank_shift": None,
                "weights_json": json.dumps(normalized_weights(scenario_weights),sort_keys=True)})
            continue
        ranks = {r["spell_id"]: r["rank"] for r in alternative if r["eligible"]}
        changes = [abs(ranks[k]-baseline[k]) for k in baseline.keys() & ranks.keys()]
        sensitivity.append({"scenario": name, "status": "ok", "minimum_minutes": threshold,
            "cohort_size": details["cohort_size"], "candidate_count": len(ranks),
            "top_k_overlap": len(baseline_top & {k for k,v in ranks.items() if v <= top_k}),
            "baseline_top_k_count": len(baseline_top), "max_absolute_rank_shift": max(changes, default=None),
            "weights_json": json.dumps(details["weights"],sort_keys=True)})
        for key in sorted(baseline.keys() | ranks.keys()):
            before, after = baseline.get(key), ranks.get(key)
            shifts.append({"scenario": name, "spell_id": key, "baseline_rank": before, "alternative_rank": after,
                "rank_shift": after-before if before is not None and after is not None else None})
    shortlist = sorted((r for r in comparisons if r["eligible"] and r["rank"] <= top_k), key=lambda r:r["rank"])
    return {"comparisons": comparisons, "contributions": explanations, "shortlist": shortlist,
            "sensitivity": sensitivity, "sensitivity_ranks": shifts, "summary": summary}

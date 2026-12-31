"""On-demand deterministic scoring on the verified historical source snapshot."""

import csv
from functools import lru_cache
from math import fsum, isclose, isfinite
from pathlib import Path
import sqlite3
import time
import unicodedata

from ..dynamic import (
    DEFAULT_SOURCE,
    FEATURES,
    GROUPS,
    ORIGINAL,
    THRESHOLDS,
    cohort,
    pairs,
    shortlist,
    strategies,
    verify,
)
from ..similarity import normalized_weights
from .contracts import GroupAdjustment, MetricWeight, Scenario, ScenarioPatch

LIMITATIONS = [
    "Historical La Liga 2017/18 data; ages and clubs refer to that season.",
    "Recorded nominal positions are broad groups; team style, role and opportunities influence rates.",
    "Similarity describes weighted percentile resemblance, not player quality or future performance.",
    "Transfer value, contracts, availability, current ability and tactical suitability are unsupported.",
    "Three inconsistent team-matches were quarantined; no missing feature is imputed.",
]
METRIC_GROUPS = {
    "Defensive contribution": ("interception_tags_90", "ground_duel_win_pct"),
    "Progression": ("progressive_completed_passes_90",),
    "Chance creation": ("chance_creating_actions_90",),
    "Passing and distribution": ("passes_90", "pass_accuracy_pct"),
    "Goal threat": ("shots_90", "goals_90"),
}
DEFINITIONS = {
    "progressive_completed_passes_90": "Completed passes gaining at least 10 longitudinal pitch-coordinate units per 90; proxy.",
    "chance_creating_actions_90": "Events with a key-pass or assist tag per 90.",
    "shots_90": "Provider-defined shot events including specified free-kick and penalty shots per 90.",
    "interception_tags_90": "Interception-tagged events per 90.",
    "ground_duel_win_pct": "Won ground-duel records as a percentage of known outcomes.",
    "passes_90": "Pass events per 90.",
    "pass_accuracy_pct": "Completed passes as a percentage of known pass outcomes.",
    "goals_90": "Attributed goals excluding own goals per 90.",
}


def clean_query(value):
    return " ".join(
        "".join(
            c
            for c in unicodedata.normalize("NFKD", value.casefold())
            if not unicodedata.combining(c)
        ).split()
    )


def available_features(group):
    return [f for f in FEATURES if any(f in w for w in strategies(group).values())]


def resolved_weights(group, scenario):
    presets = strategies(group)
    if not presets:
        raise ValueError("Choose a supported outfield reference spell")
    name = scenario.strategy
    if name == "Position default":
        name = ORIGINAL if group == "MID" else "Balanced"
    if name != "Custom":
        if name not in presets:
            raise ValueError("Strategy is unavailable for this position")
        return name, presets[name]
    submitted = {w.feature: w.weight for w in scenario.weights or []}
    if len(submitted) != len(scenario.weights or []) or set(submitted) - set(
        available_features(group)
    ):
        raise ValueError("Use unique, supported metrics for the reference position")
    norm = {f: w for f, w in normalized_weights(submitted).items() if w > 0}
    # Match equivalent presets to their original feature evaluation order.
    for preset in presets.values():
        if norm.keys() == preset.keys() and all(
            isclose(norm[f], preset[f], rel_tol=0, abs_tol=1e-14) for f in norm
        ):
            return name, preset
    return name, {f: norm[f] for f in FEATURES if f in norm}


class ReferenceRequired(ValueError):
    """This analytical operation needs a reference player."""


class RecruitmentEngine:
    def __init__(self, source=DEFAULT_SOURCE):
        self.source = Path(source)
        self.manifest = verify(self.source)
        from ..dynamic import read_profiles

        self.rows = read_profiles(self.source / "player_season_stats.csv")
        self.profiles = {r["spell_id"]: r for r in self.rows}
        with (self.source / "quality.csv").open(
            encoding="utf-8-sig", newline=""
        ) as handle:
            self.quality = {r["metric"]: r["value"] for r in csv.DictReader(handle)}
        self.clubs = {r["team_id"]: r["team_name"] for r in self.rows}
        self.default = Scenario(reference_id=self.manifest["benchmark_spell_id"])

    @lru_cache(maxsize=9)
    def population(self, group, minimum):
        return cohort(self.rows, group, minimum)

    def identity(self, spell_id):
        if spell_id not in self.profiles:
            raise ValueError(
                "Player spell not found; search for the stable historical identity first"
            )
        row = self.profiles[spell_id]
        return {
            k: row[k]
            for k in (
                "spell_id",
                "player_id",
                "team_id",
                "player_name",
                "team_name",
                "age",
                "minutes",
                "position_group",
            )
        }

    def search(self, query="", position=None, offset=0, limit=20):
        needle = clean_query(query)

        def matches(q):
            return [
                r
                for r in self.rows
                if (not position or r["position_group"] == position)
                and all(
                    part in clean_query(r["player_name"] + " " + r["team_name"])
                    for part in q.split()
                )
            ]

        found = matches(needle)
        # Source names can use initials. The surname fallback returns choices, never an inferred identity.
        fallback = not found and len(needle.split()) > 1
        if fallback:
            found = matches(needle.split()[-1])
        found.sort(
            key=lambda r: (clean_query(r["player_name"]), r["team_id"], r["player_id"])
        )
        return {
            "total": len(found),
            "offset": offset,
            "fallback": fallback,
            "players": [
                self.identity(r["spell_id"]) for r in found[offset : offset + limit]
            ],
        }

    def resolve(self, query):
        if query in self.profiles:
            return {"status": "resolved", "player": self.identity(query)}
        result = self.search(query, limit=20)
        if result["total"] == 1 and not result["fallback"]:
            return {"status": "resolved", "player": result["players"][0]}
        return {"status": "ambiguous" if result["total"] else "missing", **result}

    def validate(self, scenario):
        reference = self.identity(scenario.reference_id)
        group = reference["position_group"]
        if group not in GROUPS:
            raise ValueError("Goalkeeper comparisons are unavailable")
        by_id, ranks, _ = self.population(group, scenario.cohort_minimum)
        if len(by_id) < 2 or scenario.reference_id not in by_id:
            raise ValueError(
                "Reference has insufficient exposure or completeness for this cohort"
            )
        if set(scenario.club_ids) - self.clubs.keys():
            raise ValueError("Unknown candidate club ID")
        if scenario.peer_id and scenario.peer_id not in by_id:
            raise ValueError(
                "Comparison player must belong to the same complete-case position cohort"
            )
        return resolved_weights(group, scenario)

    def patch(self, current, patch: ScenarioPatch):
        if current is None:
            if not patch.reference_id:
                raise ReferenceRequired(
                    "Select a reference player to start this analysis."
                )
            current = Scenario(reference_id=patch.reference_id)
        data = current.model_dump()
        updates = patch.model_dump(exclude_unset=True)
        explicit_peer = "peer_id" in patch.model_fields_set
        if explicit_peer:
            data["peer_id"] = patch.peer_id
        for key, value in updates.items():
            if key != "peer_id" and value is not None:
                data[key] = value
        old_group = self.identity(current.reference_id)["position_group"]
        new_group = self.identity(data["reference_id"])["position_group"]
        if new_group != old_group:
            if patch.strategy is None and patch.weights is None:
                data["strategy"], data["weights"] = "Position default", None
            if not explicit_peer:
                data["peer_id"] = None
        if patch.weights is not None:
            data["strategy"] = "Custom"
        elif patch.strategy is not None and patch.strategy != "Custom":
            data["weights"] = None
        if (
            not explicit_peer
            and data["peer_id"]
            and data["cohort_minimum"] != current.cohort_minimum
        ):
            if (
                new_group in GROUPS
                and data["peer_id"]
                not in self.population(new_group, data["cohort_minimum"])[0]
            ):
                data["peer_id"] = None
        result = Scenario.model_validate(data)
        self.validate(result)
        return result

    def adjust(self, scenario, adjustment: GroupAdjustment):
        if scenario is None:
            raise ReferenceRequired(
                "Select a reference player before changing weights."
            )
        _, weights = self.validate(scenario)
        selected = set(METRIC_GROUPS[adjustment.group]) & weights.keys()
        if not selected:
            raise ValueError(
                "That metric group has zero active weight; specify explicit weights to introduce it"
            )
        revised = [
            MetricWeight(
                feature=f, weight=w * adjustment.factor if f in selected else w
            )
            for f, w in weights.items()
        ]
        return self.patch(scenario, ScenarioPatch(weights=revised))

    def _ranking(self, scenario):
        if scenario is None:
            raise ReferenceRequired("Select a reference player to start this analysis.")
        name, weights = self.validate(scenario)
        reference = self.profiles[scenario.reference_id]
        by_id, ranks, incomplete = self.population(
            reference["position_group"], scenario.cohort_minimum
        )
        ordered = pairs(by_id, ranks, scenario.reference_id, weights)
        eligible = shortlist(
            ordered,
            reference,
            scenario.min_age,
            scenario.max_age,
            scenario.min_minutes,
            scenario.min_score,
            scenario.exclude_reference_club,
            set(scenario.club_ids) or None,
        )
        return reference, by_id, ranks, incomplete, name, weights, ordered, eligible

    def results(self, scenario):
        started = time.perf_counter()
        reference, by_id, ranks, incomplete, name, weights, ordered, eligible = (
            self._ranking(scenario)
        )
        rows = [
            self.identity(p["candidate_spell_id"])
            | {"similarity": p["similarity"], "rank": p["rank"]}
            for p in eligible[: scenario.top_k]
        ]
        return {
            "reference": self.identity(scenario.reference_id),
            "strategy": name,
            "weights": weights,
            "cohort_size": len(by_id),
            "incomplete_profiles": incomplete,
            "eligible_count": len(eligible),
            "candidates": rows,
            "dataset": self.dataset(),
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 3),
        }

    def compare(self, scenario, peer_id=None):
        ref, by_id, ranks, _, name, weights, ordered, eligible = self._ranking(scenario)
        peer = (
            peer_id
            or scenario.peer_id
            or (eligible[0]["candidate_spell_id"] if eligible else None)
        )
        if not peer:
            return None
        if peer not in by_id:
            raise ValueError(
                "Comparison player must belong to the same complete-case position cohort"
            )
        pair = next(p for p in ordered if p["candidate_spell_id"] == peer)
        rank = next(
            (p["rank"] for p in eligible if p["candidate_spell_id"] == peer), None
        )
        reasons = []
        candidate = by_id[peer]
        if candidate["player_id"] == ref["player_id"]:
            reasons.append("Reference person")
        if (
            candidate["age"] is None
            or not scenario.min_age <= candidate["age"] <= scenario.max_age
        ):
            reasons.append("Age")
        if candidate["minutes"] < scenario.min_minutes:
            reasons.append("Minutes")
        if pair["similarity"] < scenario.min_score:
            reasons.append("Similarity threshold")
        if scenario.exclude_reference_club and candidate["team_id"] == ref["team_id"]:
            reasons.append("Reference club")
        if scenario.club_ids and candidate["team_id"] not in scenario.club_ids:
            reasons.append("Selected clubs")
        metrics = []
        for f in available_features(ref["position_group"]):
            w = weights.get(f, 0)
            a, b = ranks[f][scenario.reference_id], ranks[f][peer]
            metrics.append(
                {
                    "feature": f,
                    "label": FEATURES[f],
                    "weight": w,
                    "reference_value": ref[f],
                    "peer_value": candidate[f],
                    "reference_percentile": a,
                    "peer_percentile": b,
                    "gap": b - a,
                    "contribution": w * (b - a) ** 2,
                }
            )
        return {
            "reference": self.identity(scenario.reference_id),
            "peer": self.identity(peer),
            "similarity": pair["similarity"],
            "rank": rank,
            "ineligibility": reasons,
            "cohort_size": len(by_id),
            "strategy": name,
            "metrics": sorted(
                metrics, key=lambda row: (-row["contribution"], row["feature"])
            ),
            "dataset": self.dataset(),
        }

    def compare_scenarios(self, before, after):
        if before is None or after is None:
            raise ReferenceRequired("Select two recruitment scenarios to compare.")

        def indexed(scenario):
            *_, ordered, eligible = self._ranking(scenario)
            return (
                {p["candidate_spell_id"]: p for p in ordered},
                {p["candidate_spell_id"]: p["rank"] for p in eligible},
                [p["candidate_spell_id"] for p in eligible[: scenario.top_k]],
            )

        a, ar, atop = indexed(before)
        b, br, btop = indexed(after)
        same_reference = before.reference_id == after.reference_id
        same_cohort = (
            self.identity(before.reference_id)["position_group"],
            before.cohort_minimum,
        ) == (self.identity(after.reference_id)["position_group"], after.cohort_minimum)
        before_weights, after_weights = (
            self.validate(before)[1],
            self.validate(after)[1],
        )
        ranks = (
            self.population(
                self.identity(after.reference_id)["position_group"],
                after.cohort_minimum,
            )[1]
            if same_reference and same_cohort
            else {}
        )
        rows = []
        for key in dict.fromkeys(btop + atop):
            old = a[key]["similarity"] if key in a else None
            new = b[key]["similarity"] if key in b else None
            contributions = []
            if ranks and key in a and key in b:
                for f in set(before_weights) | set(after_weights):
                    gap = ranks[f][key] - ranks[f][after.reference_id]
                    delta = (
                        after_weights.get(f, 0) - before_weights.get(f, 0)
                    ) * gap**2
                    contributions.append(
                        {"feature": f, "label": FEATURES[f], "distance_change": delta}
                    )
                contributions.sort(
                    key=lambda row: (-abs(row["distance_change"]), row["feature"])
                )
            rows.append(
                self.identity(key)
                | {
                    "before_rank": ar.get(key),
                    "after_rank": br.get(key),
                    "rank_change": ar[key] - br[key]
                    if key in ar and key in br
                    else None,
                    "before_score": old,
                    "after_score": new,
                    "score_change": new - old
                    if old is not None and new is not None
                    else None,
                    "status": "Retained"
                    if key in atop and key in btop
                    else "Entered"
                    if key in btop
                    else "Left",
                    "distance_changes": contributions,
                }
            )
        return {
            "before": before.model_dump(),
            "after": after.model_dump(),
            "before_weights": before_weights,
            "after_weights": after_weights,
            "before_eligible": len(ar),
            "after_eligible": len(br),
            "same_reference": same_reference,
            "same_cohort": same_cohort,
            "entered": len(set(btop) - set(atop)),
            "left": len(set(atop) - set(btop)),
            "rows": rows,
            "dataset": self.dataset(),
        }

    def screen_position(
        self, group, preset, max_age, min_minutes, cohort_minimum, limit
    ):
        """Explicit descriptive weighted activity index; no reference or similarity is inferred."""
        by_id, ranks, _ = self.population(group, cohort_minimum)
        if preset not in strategies(group):
            raise ValueError("Unsupported strategy for position")
        weights = strategies(group)[preset]
        ordered = []
        for key, row in by_id.items():
            if (
                row["age"] is not None
                and row["age"] <= max_age
                and row["minutes"] >= min_minutes
            ):
                value = fsum(w * ranks[f][key] for f, w in weights.items())
                ordered.append((key, value))
        ordered.sort(
            key=lambda item: (
                -item[1],
                by_id[item[0]]["player_id"],
                by_id[item[0]]["team_id"],
            )
        )
        return {
            "dataset": self.dataset(),
            "cohort_size": len(by_id),
            "eligible_count": len(ordered),
            "position": group,
            "strategy": preset,
            "weights": weights,
            "max_age": max_age,
            "min_minutes": min_minutes,
            "interpretation": "Weighted mean measured percentile activity; not similarity or quality.",
            "players": [
                self.identity(k) | {"activity_index": v} for k, v in ordered[:limit]
            ],
        }

    def dataset(self):
        comp = self.manifest["competition"]
        return {
            "source": "Wyscout / Pappalardo and Massucco (2019), CC BY 4.0",
            "competition": comp["name"],
            "season": comp["season"],
            "run_id": self.manifest["run_id"],
            "age_reference_date": comp["age_reference_date"],
        }

    def catalog(self):
        return {
            "dataset": self.dataset(),
            "groups": list(GROUPS),
            "cohort_thresholds": list(THRESHOLDS),
            "clubs": [
                {"id": k, "name": v}
                for k, v in sorted(self.clubs.items(), key=lambda item: item[1])
            ],
            "metrics": [
                {"feature": f, "label": FEATURES[f], "definition": DEFINITIONS[f]}
                for f in FEATURES
            ],
            "positions": {
                g: {"features": available_features(g), "strategies": strategies(g)}
                for g in GROUPS
            },
            "metric_groups": METRIC_GROUPS,
            "limitations": LIMITATIONS,
        }

    def data_quality(self):
        keys = (
            "matches",
            "events",
            "valid_appearances",
            "valid_nominal_minutes",
            "team_matches_quarantined",
            "player_season_spells",
        )
        return {
            "dataset": self.dataset(),
            "quality": {k: int(self.quality[k]) for k in keys},
            "limitations": LIMITATIONS,
        }

    def player_profile(self, spell_id, cohort_minimum=900):
        person = self.identity(spell_id)
        row = self.profiles[spell_id]
        group = row["position_group"]
        ranks = self.population(group, cohort_minimum)[1] if group in GROUPS else {}
        return {
            "player": person,
            "dataset": self.dataset(),
            "cohort_minimum": cohort_minimum,
            "metrics": [
                {
                    "feature": f,
                    "label": FEATURES[f],
                    "value": row[f]
                    if row[f] is not None and isfinite(row[f])
                    else None,
                    "percentile": ranks.get(f, {}).get(spell_id),
                }
                for f in FEATURES
            ],
        }


def open_warehouse_readonly(path):
    """Optional fixed-query local warehouse inspection; never a model tool."""
    connection = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    connection.execute("PRAGMA query_only=ON")
    return connection

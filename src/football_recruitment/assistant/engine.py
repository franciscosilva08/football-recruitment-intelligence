"""On-demand deterministic scoring on the verified historical source snapshot."""

import csv
from collections import Counter
import re
from functools import lru_cache
from math import fsum, isclose, isfinite
from pathlib import Path
import sqlite3
import time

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
from ..multileague import validate_catalog
from .contracts import GroupAdjustment, MetricWeight, Scenario, ScenarioPatch
from .player_lookup import HistoricalScopeError, SEASON, clean_query, legacy_terms, matches_name, season_label, tokens

LIMITATIONS = [
    "Historical match data; ages and clubs refer to the displayed competition-season.",
    "Recorded nominal positions are broad groups; team style, role and opportunities influence rates.",
    "Similarity describes weighted percentile resemblance, not player quality or future performance.",
    "Transfer value, contracts, availability, current ability and tactical suitability are unsupported.",
    "Incomplete and inconsistent exposures are quarantined; missing features are excluded without imputation.",
    "Cross-league percentiles describe activity in the selected cohorts. They do not measure league strength or equal absolute quality.",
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


class ClubScopeConflict(ValueError):
    """These candidate clubs have no profiles in the selected competition-seasons."""

    def __init__(self, names, compatible_ids):
        labels = ", ".join(names)
        super().__init__(f"Outside the selected candidate competitions: {labels}. Remove or replace these club filters to continue.")
        self.compatible_ids = compatible_ids


class SelectionError(ValueError):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class RecruitmentEngine:
    def __init__(self, source=DEFAULT_SOURCE, catalog=None):
        self.source = Path(source)
        self.manifest = verify(self.source)
        from ..dynamic import read_profiles

        self.rows = read_profiles(self.source / "player_season_stats.csv")
        comp = self.manifest["competition"]
        self.baseline_scope = "spain"
        self.coverage = {}
        self.scopes = {self.baseline_scope: comp}
        self.catalog_run = None
        if catalog is not None:
            catalog = Path(catalog)
            manifest = validate_catalog(catalog)
            self.catalog_run = manifest["exports"]["player_profiles.csv"][:16]
            self.coverage = manifest["scopes"]
            self.scopes.update({key: receipt["competition"] for key, receipt in self.coverage.items()})
            with (catalog / "player_profiles.csv").open(encoding="utf-8-sig", newline="") as stream:
                for row in csv.DictReader(stream):
                    if row["scope"] == self.baseline_scope:
                        continue
                    for field in ("competition_id", "season_id", "team_id", "player_id", "minutes", "age"):
                        row[field] = int(row[field]) if row[field] else None
                    for feature in FEATURES:
                        row[feature] = float(row[feature]) if row[feature] else None
                    self.rows.append(row)
        for row in self.rows:
            row.setdefault("scope", self.baseline_scope)
            scope = self.scopes[row["scope"]]
            row.update(competition=scope["name"], season=scope["season"])
        self.profiles = {r["spell_id"]: r for r in self.rows}
        if len(self.profiles) != len(self.rows):
            raise ValueError("Duplicate league profile identity")
        self.season_rows = {key: [] for key in self.scopes}
        for row in self.rows:
            self.season_rows[row["scope"]].append(row)
        self.scope_clubs = {
            key: {row["team_id"]: row["team_name"] for row in rows}
            for key, rows in self.season_rows.items()
        }
        self.search_labels = {
            row["spell_id"]: clean_query(f"{row['player_name']} {row['team_name']}")
            for row in self.rows
        }
        self.identity_terms = {
            row["spell_id"]: (tokens(row["player_name"]), tokens(row["team_name"]))
            for row in self.rows
        }
        with (self.source / "quality.csv").open(
            encoding="utf-8-sig", newline=""
        ) as handle:
            self.quality = {r["metric"]: r["value"] for r in csv.DictReader(handle)}
        self.clubs = {r["team_id"]: r["team_name"] for r in self.rows}
        self.default = Scenario(reference_id=self.manifest["benchmark_spell_id"])

    @lru_cache(maxsize=96)
    def population(self, group, minimum, scopes=(), normalisation="within_competition"):
        scopes = scopes or (self.baseline_scope,)
        if len(scopes) == 1:
            return cohort(self.season_rows[scopes[0]], group, minimum)
        partitions = [self.population(group, minimum, (key,)) for key in scopes]
        if any(len(part[0]) < 20 for part in partitions):
            raise SelectionError("insufficient_sample", "Cross-league scoring requires at least 20 complete profiles per competition-season and position. Review the selected competitions or cohort minutes.")
        if normalisation == "pooled":
            return cohort([row for key in scopes for row in self.season_rows[key]], group, minimum)
        by_id, ranks, incomplete = {}, {}, 0
        for players, percentiles, missing in partitions:
            by_id.update(players)
            incomplete += missing
            for metric, values in percentiles.items():
                ranks.setdefault(metric, {}).update(values)
        return by_id, ranks, incomplete

    def candidate_scopes(self, scenario):
        requested = scenario.candidate_scopes or [self.profiles[scenario.reference_id]["scope"]]
        if set(requested) - self.scopes.keys():
            raise ValueError("Unknown competition-season. Check which seasons are available.")
        return set(requested)

    def scenario_population(self, scenario):
        return self.population(*self.cohort_key(scenario))

    def cohort_key(self, scenario):
        reference = self.profiles[scenario.reference_id]
        keys = self.candidate_scopes(scenario) | {reference["scope"]}
        return reference["position_group"], scenario.cohort_minimum, tuple(sorted(keys)), scenario.normalisation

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
                "scope",
                "competition",
                "competition_id",
                "season",
                "season_id",
            )
        }

    def lookup_scopes(self, scope=None, season_id=None, *, competition=None, season=None):
        if scope is not None and scope not in self.scopes:
            raise HistoricalScopeError("Unknown competition-season")
        if season_id is not None and not any(s["season_id"] == season_id for s in self.scopes.values()):
            raise HistoricalScopeError("Unknown season")
        if season is not None:
            match = SEASON.fullmatch(season.strip())
            season = season_label(match) if match else season
        scopes = {
            key for key, entry in self.scopes.items()
            if (scope is None or key == scope)
            and (competition is None or clean_query(entry["name"]) == clean_query(competition))
            and (season_id is None or entry["season_id"] == season_id)
            and (season is None or entry["season"] == season)
        }
        if not scopes:
            raise HistoricalScopeError("Season does not belong to the requested competition-season, or the competition is unavailable")
        return scopes

    def search(self, query="", position=None, offset=0, limit=20, scope=None, season_id=None,
               *, selection=None, scenario=None, include_unavailable=False):
        scopes = self.lookup_scopes(scope, season_id)
        needle = clean_query(query)
        qualified = re.fullmatch(r"(.+?)\s+(?:from|at)\s+(.+)", needle)
        if qualified:
            needle, club = qualified.groups()

        def matches(q):
            return [
                r
                for r in self.rows
                if (not position or r["position_group"] == position)
                and r["scope"] in scopes
                and (
                    all(part in clean_query(r["player_name"]) for part in q.split())
                    and all(part in clean_query(r["team_name"]) for part in club.split())
                    if qualified else
                    all(part in self.search_labels[r["spell_id"]] for part in q.split())
                )
            ]

        found = matches(needle)
        # Source names can use initials. The surname fallback returns choices, never an inferred identity.
        fallback = not qualified and not found and len(needle.split()) > 1
        if fallback:
            found = matches(needle.split()[-1])
        found.sort(
            key=lambda r: (clean_query(r["player_name"]), r["team_id"], r["player_id"])
        )
        if selection:
            profiles = []
            available = 0
            for row in found:
                eligibility = self.selection_option(row, scenario, selection)
                eligible = eligibility["status"] == "eligible"
                available += eligible
                if eligible or include_unavailable:
                    profiles.append((row, eligibility))
            players = []
            minimum = (scenario or self.default).cohort_minimum
            for row, eligibility in profiles[offset : offset + limit]:
                if eligibility["status"] in {"insufficient_minutes", "insufficient_sample"}:
                    eligibility["alternatives"] = [
                        {"minimum": threshold, **option}
                        for threshold in THRESHOLDS if threshold < minimum
                        if (option := self.selection_option(row, scenario, selection, threshold))["status"] == "eligible"
                    ]
                players.append(self.identity(row["spell_id"]) | {"eligibility": eligibility})
            return {"total": len(profiles), "matched_profiles": len(found), "eligible_profiles": available,
                    "offset": offset, "fallback": fallback, "players": players}
        return {
            "total": len(found),
            "offset": offset,
            "fallback": fallback,
            "players": [
                self.identity(r["spell_id"]) for r in found[offset : offset + limit]
            ],
        }

    def resolve(self, query=None, scope=None, season_id=None, *, player_name=None,
                club=None, competition=None, season=None, position=None):
        """Resolve only a uniquely supported spell after validating every qualifier."""
        if position is not None and position not in (*GROUPS, "GKP"):
            raise ValueError("Unknown position group")
        scopes = self.lookup_scopes(scope, season_id, competition=competition, season=season)
        key = query or player_name
        if key in self.profiles:
            if self.profiles[key]["scope"] in scopes:
                row = self.profiles[key]
                if (position is None or row["position_group"] == position) and (
                    club is None or matches_name(tokens(club), self.identity_terms[key][1])
                ):
                    return {"status": "resolved", "player": self.identity(key)}
            return {"status": "missing", "total": 0, "offset": 0, "fallback": False, "players": []}

        legacy = query is not None
        club_from_query = None
        if legacy:
            catalog_names = {clean_query(entry["name"]) for entry in self.scopes.values()}
            player_name, club_from_query, named_competition, named_season = legacy_terms(query, catalog_names)
            scopes &= self.lookup_scopes(competition=named_competition, season=named_season)
            if not scopes:
                raise HistoricalScopeError("Lookup text conflicts with the competition or season filters")

        name = tokens(player_name or "")
        club_terms = [tokens(value) for value in (club, club_from_query) if value is not None]
        found = []
        for key, row in self.profiles.items():
            if row["scope"] not in scopes or (position is not None and row["position_group"] != position):
                continue
            source_name, source_club = self.identity_terms[key]
            if not all(matches_name(terms, source_club) for terms in club_terms):
                continue
            direct = matches_name(name, source_name, initials=True)
            combined = legacy and club_from_query is None and any(
                matches_name(name[:split], source_name, initials=True)
                and matches_name(name[split:], source_club)
                for split in range(1, len(name))
            )
            if direct or combined:
                found.append(key)
        if len(found) == 1:
            return {"status": "resolved", "player": self.identity(found[0])}
        found.sort(key=lambda key: (self.identity_terms[key], key))
        return {"status": "ambiguous" if found else "missing", "total": len(found),
                "offset": 0, "fallback": False, "players": [self.identity(key) for key in found[:20]]}

    def validate_profile(self, row, group, minimum):
        if row["position_group"] not in GROUPS:
            raise SelectionError("unsupported_position", "Goalkeeper metrics are outside the outfield model. Choose an outfield player.")
        if row["position_group"] != group:
            raise SelectionError("incompatible_cohort", "Choose a comparison player from the same position group as the reference.")
        minutes = row["minutes"]
        if minutes is None or minutes < minimum:
            raise SelectionError("insufficient_minutes", f"{minutes or 0:,} verified minutes. This cohort requires {minimum:,} minutes.")
        if row["spell_id"] not in self.population(group, minimum, (row["scope"],))[0]:
            raise SelectionError("incomplete_metrics", "Required position metrics are incomplete. Choose a profile with complete historical metrics.")

    def selection_option(self, row, scenario, role, threshold=None):
        patch = {"reference_id" if role == "reference" else "peer_id": row["spell_id"]}
        added_scope = None
        if role == "peer":
            if scenario is None:
                return {"status": "incompatible_cohort", "message": "Select a reference before choosing a comparison player."}
            scopes = self.candidate_scopes(scenario)
            if row["scope"] not in scopes:
                patch["candidate_scopes"] = sorted(scopes | {row["scope"]})
                added_scope = f"{row['competition']} {row['season']}"
        if threshold is not None:
            patch["cohort_minimum"] = threshold
        try:
            self.patch(scenario, ScenarioPatch(**patch))
        except SelectionError as error:
            return {"status": error.status, "message": str(error)}
        except ClubScopeConflict:
            return {"status": "incompatible_cohort", "message": "Current club filters conflict with this competition. Review the club filters in Recruitment."}
        return {"status": "eligible", "patch": patch, "added_scope": added_scope}

    def validate(self, scenario):
        reference = self.identity(scenario.reference_id)
        group = reference["position_group"]
        self.validate_profile(reference, group, scenario.cohort_minimum)
        if scenario.peer_id:
            self.validate_profile(self.identity(scenario.peer_id), group, scenario.cohort_minimum)
        if set(scenario.club_ids) - self.clubs.keys():
            raise ValueError("Unknown candidate club ID")
        clubs = set().union(*(self.scope_clubs[key] for key in self.candidate_scopes(scenario)))
        incompatible = [self.clubs[key] for key in scenario.club_ids if key not in clubs]
        if incompatible:
            raise ClubScopeConflict(incompatible, [key for key in scenario.club_ids if key in clubs])
        by_id, _, _ = self.scenario_population(scenario)
        if len(by_id) < 2:
            raise SelectionError("insufficient_sample", "At least two complete profiles are needed in this cohort. Review the cohort minutes or choose another reference.")
        if scenario.peer_id and scenario.peer_id not in by_id:
            raise SelectionError("incompatible_cohort", "The comparison player is outside the active analytical cohort. Review the competition selection.")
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
            and any(data[field] != getattr(current, field) for field in
                    ("cohort_minimum", "candidate_scopes", "reference_id", "normalisation"))
        ):
            if (
                new_group in GROUPS
                and data["peer_id"] not in self.scenario_population(Scenario.model_validate(data))[0]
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
        by_id, ranks, incomplete = self.scenario_population(scenario)
        candidate_scopes = self.candidate_scopes(scenario)
        ordered = pairs(by_id, ranks, scenario.reference_id, weights)
        eligible = shortlist(
            [row for row in ordered if by_id[row["candidate_spell_id"]]["scope"] in candidate_scopes],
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
        cohort_by_scope = Counter(profile["scope"] for profile in by_id.values())
        eligible_by_scope = Counter(by_id[pair["candidate_spell_id"]]["scope"] for pair in eligible)
        candidate_coverage = [
            {"scope": key, "competition": self.scopes[key]["name"], "season": self.scopes[key]["season"],
             "cohort_size": cohort_by_scope[key], "eligible_count": eligible_by_scope[key]}
            for key in sorted(self.candidate_scopes(scenario))
        ]
        return {
            "reference": self.identity(scenario.reference_id),
            "strategy": name,
            "weights": weights,
            "cohort_size": len(by_id),
            "incomplete_profiles": incomplete,
            "eligible_count": len(eligible),
            "candidate_coverage": candidate_coverage,
            "candidates": rows,
            "dataset": self.dataset(scenario=scenario),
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
        if candidate["scope"] not in self.candidate_scopes(scenario):
            reasons.append("Selected competitions")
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
            "dataset": self.dataset(scenario=scenario),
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
        same_cohort = self.cohort_key(before) == self.cohort_key(after)
        before_weights, after_weights = (
            self.validate(before)[1],
            self.validate(after)[1],
        )
        ranks = (
            self.scenario_population(after)[1]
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
            "dataset": self.dataset(scenario=after),
        }

    def screen_position(
        self, group, preset, max_age, min_minutes, cohort_minimum, limit,
        candidate_scopes=(), normalisation="within_competition",
    ):
        """Explicit descriptive weighted activity index; no reference or similarity is inferred."""
        scopes = tuple(sorted(candidate_scopes or (self.baseline_scope,)))
        if len(set(scopes)) != len(scopes):
            raise ValueError("Duplicate competition-season filters")
        if set(scopes) - self.scopes.keys():
            raise ValueError("Unknown competition-season. Check which seasons are available.")
        by_id, ranks, _ = self.population(group, cohort_minimum, scopes, normalisation)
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
            "dataset": self.dataset(scopes=scopes, normalisation=normalisation),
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

    def dataset(self, *, scenario=None, scopes=(), normalisation="within_competition"):
        reference_scope = self.profiles[scenario.reference_id]["scope"] if scenario else None
        scopes = tuple(sorted(self.candidate_scopes(scenario))) if scenario else scopes
        normalisation = scenario.normalisation if scenario else normalisation
        comp = self.scopes[reference_scope or (scopes[0] if len(scopes) == 1 else self.baseline_scope)]
        return {
            "source": "Wyscout / Pappalardo and Massucco (2019), CC BY 4.0",
            "competition": comp["name"] if reference_scope or len(scopes) < 2 else "Multiple competitions",
            "season": comp["season"],
            "run_id": self.catalog_run if self.catalog_run and any(k != self.baseline_scope for k in (*scopes, reference_scope or self.baseline_scope)) else self.manifest["run_id"],
            "age_reference_date": comp["age_reference_date"] if reference_scope or len(scopes) < 2 else None,
            "reference_scope": reference_scope,
            "candidate_scopes": list(scopes),
            "normalisation": normalisation,
            "candidate_competitions": [self.scopes[key]["name"] for key in scopes],
            "limitations": LIMITATIONS,
        }

    def catalog(self):
        return {
            "dataset": self.dataset(),
            "coverage": [
                {
                    "scope": key,
                    "competition": scope["name"],
                    "season": scope["season"],
                    "season_id": scope["season_id"],
                    "provider": "Wyscout",
                    "age_reference_date": scope["age_reference_date"],
                    "matches": int(self.coverage.get(key, {}).get("quality", self.quality)["matches"]),
                    "events": int(self.coverage.get(key, {}).get("quality", self.quality)["events"]),
                    "profiles": len(self.season_rows[key]),
                    "quarantined_team_matches": int(self.coverage.get(key, {}).get("quality", self.quality)["team_matches_quarantined"]),
                    "clubs": [
                        {"id": club_id, "name": label}
                        for club_id, label in sorted(self.scope_clubs[key].items(), key=lambda item: item[1])
                    ],
                }
                for key, scope in sorted(self.scopes.items(), key=lambda item: (item[1]["name"], item[1]["season"]))
            ],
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
            "quality_scope": self.baseline_scope,
            "coverage": self.catalog()["coverage"],
            "limitations": LIMITATIONS,
        }

    def player_profile(self, spell_id, cohort_minimum=900):
        person = self.identity(spell_id)
        row = self.profiles[spell_id]
        group = row["position_group"]
        ranks = self.population(group, cohort_minimum, (row["scope"],))[1] if group in GROUPS else {}
        return {
            "player": person,
            "dataset": self.dataset(scopes=(row["scope"],)),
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

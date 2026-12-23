"""Dynamic scenario regression and eligibility tests."""

import csv
import math
from pathlib import Path
import unittest

from football_recruitment.dynamic import (DEFAULT_SOURCE, FEATURES, GROUPS, ORIGINAL, cohort, pairs,
                                         read_profiles, score, shortlist, strategies, verify)
from football_recruitment.similarity import normalized_weights, spell_id


def player(person, club, value, age=21, minutes=1500, group="MID"):
    return {"competition_id": 1, "season_id": 2, "player_id": person, "team_id": club,
            "position_group": group, "player_name": "Same name", "age": age, "minutes": minutes,
            **{feature: value for feature in FEATURES}}


class DynamicTests(unittest.TestCase):
    def setUp(self):
        self.rows = [player(1, 10, 4), player(1, 20, 3), player(2, 20, 4), player(3, 30, 4),
                     player(4, 10, 2), player(5, 20, 2, age=None), player(6, 20, 1, minutes=700),
                     player(7, 20, 2, group="DEF"), player(8, 30, 3, group="DEF"),
                     player(9, 20, 2, group="FWD"), player(10, 30, 3, group="FWD")]
        self.weights = strategies("MID")[ORIGINAL]

    def test_identity_filters_and_stable_ranks(self):
        by_id, ranks, _ = cohort(self.rows, "MID", 900)
        ref = spell_id(self.rows[0])
        ordered = pairs(by_id, ranks, ref, self.weights)
        result = shortlist(ordered, self.rows[0])
        self.assertEqual([r["candidate_player_id"] for r in result], [2, 3])
        self.assertTrue(all(r["similarity"] == 100 for r in result))
        self.assertEqual([r["rank"] for r in result], [1, 2])
        self.assertEqual(shortlist(ordered, self.rows[0], clubs={30})[0]["rank"], 1)
        self.assertFalse(shortlist(ordered, self.rows[0], minimum_minutes=1600))
        self.assertFalse(shortlist(ordered, self.rows[0], maximum_age=19))
        self.assertEqual(len(shortlist(ordered, self.rows[0], exclude_club=False)), 3)
        self.assertEqual(len(shortlist(ordered, self.rows[0], top_k=1)), 1)
        other = pairs(by_id, ranks, spell_id(self.rows[4]), self.weights)
        self.assertNotEqual(ordered, other)
        self.assertEqual(pairs(by_id, ranks, spell_id(self.rows[6]), self.weights), [])

    def test_cohorts_and_contributions(self):
        for group in GROUPS:
            by_id, ranks, _ = cohort(self.rows, group, 900)
            self.assertTrue(all(r["position_group"] == group for r in by_id.values()))
            ref, *others = by_id
            for weights in strategies(group).values():
                self.assertAlmostEqual(sum(weights.values()), 1)
                for key in others:
                    value = score(ranks, ref, key, weights)
                    self.assertTrue(0 <= value <= 100)
                    self.assertAlmostEqual((100 - value)**2, sum(w * (ranks[f][ref] - ranks[f][key])**2 for f, w in weights.items()))
        self.assertFalse(strategies("GKP"))
        for group, minimum in (("GKP", 900), ("MID", 901)):
            with self.assertRaises(ValueError):
                cohort(self.rows, group, minimum)
        self.assertNotEqual(cohort(self.rows, "MID", 600)[1], cohort(self.rows, "MID", 900)[1])

    def test_missing_duplicate_nonfinite_and_insufficient(self):
        self.rows[1]["passes_90"] = math.inf
        self.rows[2]["shots_90"] = None
        self.rows[3]["pass_accuracy_pct"] = math.nan
        self.rows[6]["minutes"] = None
        by_id, ranks, missing = cohort(self.rows, "MID", 900)
        self.assertEqual(missing, 3)
        self.assertNotIn(spell_id(self.rows[1]), by_id)
        self.assertNotIn(spell_id(self.rows[6]), by_id)
        self.assertEqual(pairs(by_id, ranks, spell_id(self.rows[1]), self.weights), [])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            cohort(self.rows + [self.rows[0]], "MID", 900)
        for weights in ({"shots_90": 0}, {"shots_90": -1}, {"shots_90": math.nan}):
            with self.assertRaises(ValueError):
                normalized_weights(weights)

    def test_order_independence(self):
        one, ranks, _ = cohort(self.rows, "MID", 900)
        two, other_ranks, _ = cohort(list(reversed(self.rows)), "MID", 900)
        key = spell_id(self.rows[0])
        self.assertEqual(pairs(one, ranks, key, self.weights), pairs(two, other_ranks, key, self.weights))

    @unittest.skipUnless((DEFAULT_SOURCE / "analysis_manifest.json").exists(), "Requires accepted historical analytical exports")
    def test_original_historical_scenario(self):
        manifest = verify(DEFAULT_SOURCE)
        rows = read_profiles(DEFAULT_SOURCE / "player_season_stats.csv")
        by_id, ranks, _ = cohort(rows, "MID", 900)
        reference = manifest["benchmark_spell_id"]
        result = shortlist(pairs(by_id, ranks, reference, self.weights), by_id[reference])
        self.assertEqual(len(by_id), 123)
        self.assertEqual(len(result), 27)
        with (DEFAULT_SOURCE / "shortlist.csv").open(encoding="utf-8-sig", newline="") as handle:
            original = list(csv.DictReader(handle))
        for expected, actual in zip(original, result):
            self.assertEqual(expected["spell_id"], actual["candidate_spell_id"])
            self.assertAlmostEqual(float(expected["similarity"]), actual["similarity"], places=10)
        for player_id in (14723, 8287, 3346):
            key = next(k for k, row in by_id.items() if row["player_id"] == player_id)
            self.assertTrue(shortlist(pairs(by_id, ranks, key, self.weights), by_id[key]))

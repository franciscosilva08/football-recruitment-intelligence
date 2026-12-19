"""Synthetic mathematical and recruitment eligibility tests."""

import math
import unittest

from football_recruitment.similarity import analyse, normalized_weights, percentiles


def player(person, club, age, minutes, value, position="MID"):
    return {"competition_id": 1, "season_id": 2, "player_id": person, "team_id": club,
        "player_name": f"Synthetic {person}", "team_name": f"Club {club}", "age": age,
        "minutes": minutes, "position_group": position, "shots_90": value, "passes_90": value*2}


class SimilarityTests(unittest.TestCase):
    def setUp(self):
        self.config = {"position_group":"MID", "benchmark_player_id":1,"benchmark_team_id":10,
            "minimum_minutes":900,"minimum_age":16,"maximum_age":23,"top_k":2,
            "exclude_benchmark_club":True,"include_team_ids":[],"exclude_team_ids":[],
            "weights":{"shots_90":.3,"passes_90":.7},"alternative_minimum_minutes":[600,1200]}
        self.rows = [player(1,10,29,1500,2),player(2,20,23,1000,2),player(3,30,22,1500,1),
            player(4,10,19,1300,2),player(5,20,24,1500,3),player(6,20,20,700,1),
            player(7,20,20,1500,2,"DEF"),player(1,20,21,1300,2)]

    def test_equal_profile_maximum_and_explanations_reconstruct(self):
        result = analyse(self.rows,self.config,{10,20,30})
        self.assertEqual(result["shortlist"][0]["player_id"],2)
        self.assertEqual(result["shortlist"][0]["similarity"],100)
        for comparison in result["comparisons"]:
            contributions = [r["squared_distance_contribution"] for r in result["contributions"] if r["spell_id"]==comparison["spell_id"]]
            self.assertAlmostEqual(sum(contributions),(100-comparison["similarity"])**2,places=8)

    def test_candidate_filters_after_scaling(self):
        result = analyse(self.rows,self.config,{10,20,30})
        self.assertEqual(result["summary"]["cohort_size"],6)
        self.assertEqual(result["summary"]["candidate_count"],2)
        self.assertEqual([r["player_id"] for r in result["shortlist"]],[2,3])
        self.assertTrue(all(r["player_id"]!=1 for r in result["shortlist"]))
        alternative = dict(self.config, exclude_team_ids=[20,30])
        empty = analyse(self.rows,alternative,{10,20,30})
        self.assertFalse(empty["shortlist"])
        self.assertEqual([r["similarity"] for r in result["comparisons"]],[r["similarity"] for r in empty["comparisons"]])

    def test_sensitivity_threshold_and_reproducibility(self):
        left = analyse(self.rows,self.config,{10,20,30})
        right = analyse(list(reversed(self.rows)),self.config,{10,20,30})
        self.assertEqual(left,right)
        low = next(r for r in left["sensitivity"] if r["scenario"]=="minimum_600")
        self.assertEqual(low["candidate_count"],3)

    def test_tied_percentiles(self):
        self.assertEqual(percentiles({"a":1,"b":1,"c":3}),{"a":50,"b":50,"c":100})

    def test_invalid_weights_and_missing_benchmark(self):
        for weights in ({"shots_90":float("nan")},{"shots_90":-1},{"shots_90":0},{"unknown":1}):
            with self.assertRaises(ValueError):
                normalized_weights(weights)
        with self.assertRaisesRegex(ValueError,"Benchmark"):
            analyse(self.rows[1:],self.config,{10,20,30})

    def test_null_feature_not_zero_imputed(self):
        self.rows[1]["shots_90"] = None
        result = analyse(self.rows,self.config,{10,20,30})
        self.assertEqual(result["summary"]["incomplete_feature_spells"],1)
        self.assertEqual(result["summary"]["candidate_count"],1)

    def test_zero_weight_feature_does_not_require_values_or_reappear_in_equal_weights(self):
        config = dict(self.config, weights={"shots_90": 1, "passes_90": 0})
        self.rows[0]["passes_90"] = None  # The benchmark may lack an unused feature.
        del self.rows[1]["passes_90"]
        self.rows[2]["passes_90"] = math.nan
        result = analyse(self.rows, config, {10, 20, 30})
        without_unused = analyse(self.rows, dict(config, weights={"shots_90": 1}), {10, 20, 30})
        self.assertEqual(result, without_unused)
        self.assertEqual(result["summary"]["cohort_size"], 6)
        self.assertEqual(result["summary"]["candidate_count"], 2)
        self.assertEqual({row["feature"] for row in result["contributions"]}, {"shots_90"})

    def test_omission_keeps_baseline_complete_case_cohort(self):
        self.rows[1]["passes_90"] = None
        result = analyse(self.rows, self.config, {10, 20, 30})
        omission = next(row for row in result["sensitivity"] if row["scenario"] == "omit_passes_90")
        self.assertEqual(omission["cohort_size"], result["summary"]["cohort_size"])
        self.assertEqual(omission["candidate_count"], result["summary"]["candidate_count"])
        self.assertFalse(any(row["scenario"] == "omit_passes_90" and row["spell_id"] == "1-2-20-2"
                             for row in result["sensitivity_ranks"]))


if __name__ == "__main__":
    unittest.main()

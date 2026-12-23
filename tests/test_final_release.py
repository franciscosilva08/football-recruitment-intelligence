"""Final release contract and canonical score regression checks."""

import csv
import hashlib
import json
from math import nextafter, inf
from pathlib import Path
import tempfile
import unittest
import sys

from football_recruitment.dynamic import (AUTO_PEER, BASELINE_EXPORTS, BASE_FILES, DEFAULT_OUTPUT, DYNAMIC_EXPORTS,
                                         GROUPS, THRESHOLDS, canonical_json, canonical_similarity, rank_units, verify)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from generate_dynamic_powerbi import selection_filter

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "dashboards/powerbi/DynamicRecruitment/Recruitment.Report/definition/pages"
REVIEWED_PAIR_ORDER = "d44ea31dffcfe0c0e0f4d22c35deb6964a10b61bbad7f8a231e8e0fa78b3df3c"


class FinalContractTests(unittest.TestCase):
    def baseline(self, path):
        hashes = {}
        for name in BASELINE_EXPORTS:
            (path / name).write_bytes(b"review fixture\n")
            hashes[name] = hashlib.sha256(b"review fixture\n").hexdigest()
        comp = {"competition_id": 1, "season_id": 2, "season": "test"}
        config = {"benchmark_team_id": 3, "benchmark_player_id": 4}
        source_hashes = ["a" * 64] * 4
        identity = {"methodology_version": "test", "competition": comp, "analysis": config, "source_sha256": source_hashes}
        return {"run_id": hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:20],
                "competition": comp, "config": config, "source_sha256": source_hashes, "methodology_version": "test",
                "benchmark_spell_id": "1-2-3-4", "cohort_size": 2, "candidate_count": 1, "exports_sha256": hashes}

    def test_strict_manifest_inventory_and_checksums(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            baseline = self.baseline(path)
            manifest = path / "analysis_manifest.json"
            manifest.write_text(canonical_json(baseline), encoding="utf-8")
            self.assertEqual(verify(path), baseline)
            original = baseline["exports_sha256"]
            for invalid in ({}, {k: v for k, v in original.items() if k != "shortlist.csv"},
                            {**original, "../private.csv": "a" * 64}, {**original, "teams.csv": "bad"}):
                manifest.write_text(canonical_json({**baseline, "exports_sha256": invalid}), encoding="utf-8")
                with self.assertRaises(ValueError):
                    verify(path)
            manifest.write_text(canonical_json({**baseline, "benchmark_spell_id": "invalid"}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "identity"):
                verify(path)
            manifest.write_text(canonical_json(baseline), encoding="utf-8")
            (path / "teams.csv").unlink()
            with self.assertRaisesRegex(ValueError, "teams.csv"):
                verify(path)

    def test_duplicate_keys_and_invalid_json(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            for invalid in ('{"exports_sha256": {}, "exports_sha256": {}}', '{"number": NaN}', '[]'):
                (path / "analysis_manifest.json").write_text(invalid, encoding="utf-8")
                with self.assertRaises(ValueError):
                    verify(path)

    def test_dynamic_provenance_and_scenario_inventory(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            baseline = self.baseline(path)
            for name in DYNAMIC_EXPORTS - {f"{name}.csv" for name in BASE_FILES}:
                (path / name).write_bytes(b"fixture\n")
            (path / "pair_scores.csv").write_text("scenario_key\n", encoding="utf-8")
            (path / "source_manifest.json").write_text(canonical_json(baseline), encoding="utf-8")
            (path / "cohorts.csv").write_text("cohort_key,cohort_size,incomplete_spells\n" +
                "\n".join(f"{group}|{minimum},0,0" for group in GROUPS for minimum in THRESHOLDS) + "\n", encoding="utf-8")
            dynamic = {"source_run_id": baseline["run_id"], "competition": baseline["competition"], "scenario_pair_counts": {},
                       "exports_sha256": {name: hashlib.sha256((path / name).read_bytes()).hexdigest() for name in DYNAMIC_EXPORTS}}
            manifest = path / "dynamic_manifest.json"
            manifest.write_text(canonical_json(dynamic), encoding="utf-8")
            self.assertEqual(verify(path, "dynamic_manifest.json"), dynamic)
            for field, value in (("source_run_id", "b" * 20), ("scenario_pair_counts", {"MID|900|Balanced": 4})):
                manifest.write_text(canonical_json({**dynamic, field: value}), encoding="utf-8")
                with self.assertRaises(ValueError):
                    verify(path, "dynamic_manifest.json")
            (path / "pair_scores.csv").write_text("scenario_key\nMID|900|Balanced\n", encoding="utf-8")
            dynamic["exports_sha256"]["pair_scores.csv"] = hashlib.sha256((path / "pair_scores.csv").read_bytes()).hexdigest()
            manifest.write_text(canonical_json(dynamic), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Pair score inventory"):
                verify(path, "dynamic_manifest.json")

    def test_canonical_score_and_json(self):
        ranks = {"shots_90": {"a": 100/3, "b": 100.0}, "passes_90": {"a": 50.0, "b": 50.0}}
        units = rank_units(ranks, 3)
        changed = rank_units({f: {k: nextafter(v, inf) for k, v in row.items()} for f, row in ranks.items()}, 3)
        self.assertEqual(units, changed)
        weights = {"shots_90": 25, "passes_90": 75}
        self.assertEqual(canonical_similarity(units, "a", "b", weights, 3), "66.666666666667")
        self.assertEqual(canonical_similarity(changed, "a", "a", weights, 3), "100.000000000000")
        self.assertEqual(canonical_json({"z": "é", "a": 1}), '{\n  "a": 1,\n  "z": "é"\n}\n')

    def test_saved_slicer_configuration(self):
        self.assertEqual(selection_filter("AgeMinimum", "minimum", 16)["filter"]["Where"][0]["Condition"]["In"]["Values"],
                         [[{"Literal": {"Value": "16L"}}]])
        for page in ("overview", "profile", "comparison", "talent", "methodology"):
            visuals = [json.loads(p.read_text(encoding="utf-8"))["visual"] for p in (PROJECT / page / "visuals").glob("*/visual.json")]
            slicers = [v for v in visuals if v["visualType"] == "slicer"]
            by_table = {v["query"]["queryState"]["Values"]["projections"][0]["field"]["Column"]["Expression"]["SourceRef"]["Entity"]: v for v in slicers
                        if v["query"]["queryState"]["Values"]["projections"][0]["field"]["Column"]["Property"] != "Position"}
            for table in ("ReferenceSpells", "PeerSpells", "Strategies", "CohortMinimum", "AgeMinimum", "AgeMaximum", "CandidateMinimum", "ScoreMinimum", "TopCount", "ClubPolicy"):
                self.assertIn("filter", by_table[table]["objects"]["general"][0]["properties"])
            self.assertNotIn("filter", by_table["CandidateClubs"]["objects"]["general"][0]["properties"])
            position = next(v for v in slicers if v["query"]["queryState"]["Values"]["projections"][0]["field"]["Column"]["Property"] == "Position")
            self.assertNotIn("filter", position["objects"]["general"][0]["properties"])
            if page == "talent":
                scatter = next(v for v in visuals if v["visualType"] == "scatterChart")
                state = scatter["query"]["queryState"]
                self.assertEqual(state["X"]["projections"][0]["field"]["Measure"]["Property"], "Nominal minutes")
                self.assertEqual(state["Y"]["projections"][0]["field"]["Measure"]["Property"], "Eligible score")

    @unittest.skipUnless((DEFAULT_OUTPUT / "dynamic_manifest.json").exists(), "Requires generated dynamic exports")
    def test_reviewed_pair_order_and_selectors(self):
        manifest = verify(DEFAULT_OUTPUT, "dynamic_manifest.json")
        if manifest["source_run_id"] != "7c04ee831e1cc471f591":
            self.skipTest("Requires the original historical snapshot")
        checksum = hashlib.sha256()
        with (DEFAULT_OUTPUT / "pair_scores.csv").open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                checksum.update(("\x1f".join(row[key] for key in ("scenario_key", "reference_spell_id", "candidate_spell_id", "pair_order")) + "\n").encode())
        self.assertEqual(checksum.hexdigest(), REVIEWED_PAIR_ORDER)
        with (DEFAULT_OUTPUT / "spell_selectors.csv").open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len({r["selector_label"] for r in rows}), len(rows))
        self.assertFalse(any("[" in r["selector_label"] for r in rows))
        with (DEFAULT_OUTPUT / "peer_selectors.csv").open(encoding="utf-8", newline="") as handle:
            peers = list(csv.DictReader(handle))
        self.assertEqual(peers[0]["spell_id"], AUTO_PEER)
        self.assertEqual(peers[1:], rows)

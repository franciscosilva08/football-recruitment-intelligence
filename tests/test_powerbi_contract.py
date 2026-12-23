"""Synthetic checks for the report's input contract."""

import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from generate_powerbi import verify_exports
from football_recruitment.dynamic import BASELINE_EXPORTS


class PowerBIContractTests(unittest.TestCase):
    def test_consistent_exports_then_modified_table(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            hashes = {}
            for name in BASELINE_EXPORTS:
                payload = b"synthetic_column\n1\n"
                (data / name).write_bytes(payload)
                hashes[name] = hashlib.sha256(payload).hexdigest()
            comp = {"competition_id": 1, "season_id": 2, "season": "test"}
            config = {"benchmark_team_id": 3, "benchmark_player_id": 4}
            source_hashes = ["a" * 64] * 4
            identity = {"methodology_version": "test", "competition": comp, "analysis": config, "source_sha256": source_hashes}
            manifest = {"exports_sha256": hashes, "run_id": hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:20],
                        "competition": comp, "config": config, "source_sha256": source_hashes, "methodology_version": "test",
                        "benchmark_spell_id": "1-2-3-4", "cohort_size": 2, "candidate_count": 1}
            (data / "analysis_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            verify_exports(data)
            (data / "players.csv").write_bytes(b"synthetic_column\n2\n")
            with self.assertRaisesRegex(ValueError, "inconsistent Power BI export: players.csv"):
                verify_exports(data)

    def test_incomplete_manifest_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            (data / "analysis_manifest.json").write_text('{"exports_sha256": {}}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "inventory"):
                verify_exports(data)

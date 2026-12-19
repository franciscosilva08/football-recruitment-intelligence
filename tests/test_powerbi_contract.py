"""Synthetic checks for the report's input contract."""

import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from generate_powerbi import TABLES, verify_exports


class PowerBIContractTests(unittest.TestCase):
    def test_consistent_exports_then_modified_table(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            hashes = {}
            for table in TABLES.values():
                name = f"{table}.csv"
                payload = b"synthetic_column\n1\n"
                (data / name).write_bytes(payload)
                hashes[name] = hashlib.sha256(payload).hexdigest()
            (data / "analysis_manifest.json").write_text(json.dumps({"exports_sha256": hashes}), encoding="utf-8")
            verify_exports(data)
            (data / "players.csv").write_bytes(b"synthetic_column\n2\n")
            with self.assertRaisesRegex(ValueError, "inconsistent Power BI export: players.csv"):
                verify_exports(data)

    def test_incomplete_manifest_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            (data / "analysis_manifest.json").write_text('{"exports_sha256": {}}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "every Power BI table"):
                verify_exports(data)

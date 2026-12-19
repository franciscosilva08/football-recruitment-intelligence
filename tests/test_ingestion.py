"""Synthetic tests for checksum, competition coverage and event contracts."""

import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from football_recruitment.ingestion import SourceFile, acquire
from football_recruitment.warehouse import event_row, validate_fixtures


class AcquisitionTests(unittest.TestCase):
    def test_denied_download_explains_pinned_offline_recovery(self):
        source = SourceFile("test.json", 1, "10.6084/example", "0" * 32, 1)
        with tempfile.TemporaryDirectory() as directory:
            denied = HTTPError(source.url, 403, "Forbidden", None, None)
            with patch("football_recruitment.ingestion.urlopen", side_effect=denied):
                with self.assertRaisesRegex(RuntimeError, r"HTTP 403.*10\.6084/example.*offline"):
                    acquire(source, Path(directory))
            self.assertFalse((Path(directory) / "test.json.part").exists())

    def test_pinned_sha256_checked_even_when_provider_md5_matches(self):
        payload = b"synthetic data"
        source = SourceFile("test.json", 1, "synthetic", hashlib.md5(payload).hexdigest(),
                            len(payload), "0" * 64)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / source.name
            path.write_bytes(payload)
            with self.assertRaisesRegex(ValueError, "corrupt cached file"):
                acquire(source, Path(directory), offline=True)

    def test_offline_uses_verified_cache_and_rejects_tampering(self):
        payload = b"synthetic data"
        source = SourceFile("test.json", 1, "synthetic", hashlib.md5(payload).hexdigest(), len(payload))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / source.name
            path.write_bytes(payload)
            manifest = acquire(source, Path(directory), offline=True)
            self.assertTrue(manifest["cached"])
            self.assertEqual(manifest["sha256"], hashlib.sha256(payload).hexdigest())
            path.write_bytes(b"corrupt data!!")
            with self.assertRaisesRegex(ValueError, "corrupt cached file"):
                acquire(source, Path(directory), offline=True)


def fixture(match_id, home, away):
    return {"wyId": match_id, "competitionId": 10, "seasonId": 20,
            "status": "Played", "duration": "Regular", "teamsData": {
                str(home): {"side": "home", "teamId": home},
                str(away): {"side": "away", "teamId": away}}}


class CoverageTests(unittest.TestCase):
    competition = {"competition_id": 10, "season_id": 20, "matches": 2, "teams": 2, "matches_per_team": 2}

    def test_complete_home_and_away_fixtures(self):
        audit = validate_fixtures([fixture(1, 100, 200), fixture(2, 200, 100)], self.competition)
        self.assertEqual(audit["matches"], 2)

    def test_duplicate_fixture_even_with_expected_match_count(self):
        with self.assertRaisesRegex(ValueError, "fixture coverage"):
            validate_fixtures([fixture(1, 100, 200), fixture(2, 100, 200)], self.competition)

    def test_duplicate_match_id(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            validate_fixtures([fixture(1, 100, 200), fixture(1, 200, 100)], self.competition)

    def test_missing_match(self):
        with self.assertRaisesRegex(ValueError, "fixture coverage"):
            validate_fixtures([fixture(1, 100, 200)], self.competition)


class EventTests(unittest.TestCase):
    def setUp(self):
        self.event = {"id": 1, "matchId": 2, "teamId": 3, "playerId": 0,
                      "matchPeriod": "1H", "eventSec": 9.5, "eventId": 8,
                      "eventName": "Pass", "subEventId": 85, "subEventName": "Simple pass",
                      "positions": [{"x": 45, "y": 20}], "tags": [{"id": 1801}]}

    def test_missing_actor_and_end_location_are_null(self):
        row = event_row(self.event)
        self.assertIsNone(row[3])
        self.assertEqual(row[10:14], (45, 20, None, None))
        self.assertEqual(row[14], "[1801]")

    def test_nonfinite_time_rejected(self):
        self.event["eventSec"] = float("inf")
        with self.assertRaisesRegex(ValueError, "timestamp"):
            event_row(self.event)

    def test_coordinates_outside_pitch_rejected(self):
        self.event["positions"][0]["x"] = 101
        with self.assertRaisesRegex(ValueError, "coordinates"):
            event_row(self.event)


if __name__ == "__main__":
    unittest.main()

"""Synthetic event definitions and historical age checks."""

from datetime import date
import sqlite3
import unittest

from football_recruitment.metrics import event_counts, age_on, build_metrics
from football_recruitment.warehouse import display_name, SCHEMA


class MetricTests(unittest.TestCase):
    def test_progression_and_final_third(self):
        counts = event_counts(8, 85, {1801, 302}, 50, 70)
        self.assertEqual(counts["passes"], 1)
        self.assertEqual(counts["completed_passes"], 1)
        self.assertEqual(counts["progressive_completed_passes"], 1)
        self.assertEqual(counts["final_third_entries"], 1)
        self.assertEqual(counts["chance_creating_actions"], 1)
        self.assertEqual(event_counts(8, 85, {1802}, 50, 70)["progressive_completed_passes"], 0)
        self.assertEqual(event_counts(8, 85, {1801, 1802}, 50, 70)["passes_known_outcome"], 0)

    def test_missing_endpoint_and_short_progression(self):
        self.assertEqual(event_counts(8, 85, {1801}, 50, None)["progressive_completed_passes"], 0)
        self.assertEqual(event_counts(8, 85, {1801}, 50, 59)["progressive_completed_passes"], 0)

    def test_goal_penalty_and_save_are_distinct(self):
        goal = event_counts(3, 35, {101, 1801}, 90, 100)
        self.assertEqual((goal["goals"], goal["shots"], goal["accurate_shots"]), (1, 1, 1))
        self.assertEqual(event_counts(9, 91, {101}, 90, 100)["goals"], 0)
        self.assertEqual(event_counts(7, 72, {102}, 90, 100)["goals"], 0)

    def test_duel_and_overlapping_chance_tags(self):
        counts = event_counts(1, 11, {503, 703, 1801, 301, 302}, 40, 50)
        self.assertEqual(counts["ground_duels_won"], 1)
        self.assertEqual(counts["successful_take_on_duels"], 1)
        self.assertEqual(counts["chance_creating_actions"], 1)
        self.assertEqual(event_counts(1, 10, {701}, 40, 50)["aerial_duels_won"], 0)

    def test_age_uses_reference_date_and_rejects_missing_or_implausible(self):
        reference = date(2018, 5, 20)
        self.assertEqual(age_on("1995-05-21", reference), 22)
        self.assertEqual(age_on("1995-05-20", reference), 23)
        self.assertIsNone(age_on(None, reference))
        self.assertIsNone(age_on("2017-01-01", reference))

    def test_literal_unicode_names(self):
        self.assertEqual(display_name(r"Joan Jord\u00e1n"), "Joan Jordán")

    def test_season_rates_use_pooled_denominators_and_quarantine(self):
        with sqlite3.connect(":memory:") as connection:
            connection.executescript(SCHEMA)
            connection.execute("INSERT INTO team VALUES (10,'Synthetic club')")
            connection.execute("INSERT INTO player VALUES (1,'Synthetic player','1995-01-01','MID',NULL,NULL,1)")
            connection.execute("INSERT INTO player VALUES (2,'Synthetic late substitute','1995-01-01','MID',NULL,NULL,1)")
            connection.executemany("INSERT INTO match VALUES (?,1,2,'2018-01-01',?)", [(1,1),(2,2),(3,3)])
            connection.executemany("INSERT INTO match_team VALUES (?,10,'home',0)", [(1,),(2,),(3,)])
            connection.execute("""CREATE TABLE playing_time (match_id INTEGER, team_id INTEGER,player_id INTEGER,
                minutes INTEGER,valid INTEGER,participated INTEGER,PRIMARY KEY(match_id,team_id,player_id))""")
            connection.executemany("INSERT INTO playing_time VALUES (?,10,?,?,?,1)", [(1,1,45,1),(2,1,90,1),(3,1,None,0),(2,2,0,1)])
            connection.executemany("INSERT INTO event VALUES (?, ?,10,1,'1H',5,8,'Pass',85,'Simple pass',10,20,30,40,?)",
                [(1,1,'[1801]'),(2,1,'[]'),(3,2,'[1802]'),(4,3,'[1801]')])
            build_metrics(connection,"2018-05-20")
            result = connection.execute("SELECT minutes,passes,passes_90,pass_accuracy_pct FROM player_season_stats WHERE player_id=1").fetchone()
            self.assertEqual(result,(135,3,2.0,50.0))
            self.assertIsNone(connection.execute("SELECT passes_90 FROM player_season_stats WHERE player_id=2").fetchone()[0])


if __name__ == "__main__":
    unittest.main()

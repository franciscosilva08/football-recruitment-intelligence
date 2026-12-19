"""Synthetic examples of regulation exposure, substitutions and cards."""

import unittest

from football_recruitment.playing_time import reconstruct


def roster(cards=None):
    cards = cards or {}
    return [(player, player <= 11, cards.get(player)) for player in range(1, 16)]


class PlayingTimeTests(unittest.TestCase):
    def test_substitute_and_unused_bench(self):
        rows = {r.player_id: r for r in reconstruct(roster(), [(12, 1, 60)])}
        self.assertEqual(rows[1].minutes, 60)
        self.assertEqual(rows[12].minutes, 30)
        self.assertEqual(rows[13].minutes, 0)
        self.assertFalse(rows[13].participated)
        self.assertEqual(sum(r.minutes for r in rows.values()), 990)

    def test_substitute_can_be_replaced(self):
        rows = {r.player_id: r for r in reconstruct(roster(), [(12, 1, 40), (13, 12, 70)])}
        self.assertEqual([rows[p].minutes for p in (1, 12, 13)], [40, 30, 20])

    def test_stoppage_substitution_counts_appearance_without_nominal_exposure(self):
        rows = {r.player_id: r for r in reconstruct(roster(), [(12, 1, 93)])}
        self.assertTrue(rows[12].participated)
        self.assertEqual(rows[12].minutes, 0)
        self.assertEqual(rows[1].minutes, 90)

    def test_on_field_and_bench_dismissal(self):
        rows = {r.player_id: r for r in reconstruct(roster({2: 75, 13: 80, 1: 85}), [(12, 1, 60)])}
        self.assertTrue(rows[2].dismissal_on_field)
        self.assertFalse(rows[13].dismissal_on_field)
        self.assertFalse(rows[1].dismissal_on_field)
        self.assertEqual(sum(r.minutes for r in rows.values()), 975)

    def test_inconsistent_substitution_rejected(self):
        with self.assertRaisesRegex(ValueError, "Inconsistent"):
            reconstruct(roster(), [(12, 13, 60)])
        with self.assertRaisesRegex(ValueError, "Inconsistent"):
            reconstruct(roster({12: 50}), [(12, 1, 60)])

    def test_simultaneous_substitutions(self):
        rows = {r.player_id: r for r in reconstruct(roster(), [(12, 1, 45), (13, 2, 45)])}
        self.assertEqual([rows[p].minutes for p in (1, 2, 12, 13)], [45]*4)


if __name__ == "__main__":
    unittest.main()

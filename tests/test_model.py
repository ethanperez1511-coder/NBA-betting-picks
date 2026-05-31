"""Sanity checks for the prediction model.

Run with:  python -m unittest discover -s tests -v
"""
import unittest

from nba_dashboard import model, sample_data


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.games = model.predict_all(sample_data.sample_games())

    def test_every_game_predicted(self):
        self.assertEqual(len(self.games), 3)
        for g in self.games:
            self.assertIn("model", g)
            self.assertIn("picks", g)

    def test_win_probabilities_sum_to_100(self):
        for g in self.games:
            m = g["model"]
            self.assertAlmostEqual(m["home_win_prob"] + m["away_win_prob"], 100.0, places=1)

    def test_projected_scores_match_margin_and_total(self):
        # Scores are rounded independently, so allow a small rounding tolerance.
        for g in self.games:
            m = g["model"]
            self.assertAlmostEqual(m["pred_home_score"] - m["pred_away_score"],
                                   m["pred_margin"], delta=0.15)
            self.assertAlmostEqual(m["pred_home_score"] + m["pred_away_score"],
                                   m["pred_total"], delta=0.15)

    def test_totals_are_realistic(self):
        # Defense-aware totals should land in a sane NBA range.
        for g in self.games:
            self.assertTrue(190 <= g["model"]["pred_total"] <= 260,
                            f"unrealistic total: {g['model']['pred_total']}")

    def test_favorite_has_majority_win_prob(self):
        for g in self.games:
            m = g["model"]
            if m["pred_margin"] > 0:
                self.assertGreater(m["home_win_prob"], 50)
            elif m["pred_margin"] < 0:
                self.assertGreater(m["away_win_prob"], 50)

    def test_best_bets_sorted_by_edge(self):
        best = model.best_bets(self.games)
        self.assertTrue(best)
        edges = [abs(b["edge"]) for b in best]
        self.assertEqual(edges, sorted(edges, reverse=True))

    def test_confidence_in_range(self):
        for g in self.games:
            for p in g["picks"]:
                self.assertIn(p["confidence"]["stars"], range(1, 6))
                self.assertTrue(50 <= p["confidence"]["pct"] <= 100)

    def test_american_odds_conversion(self):
        # 50% -> roughly even money; heavy favorite -> large negative.
        self.assertTrue(-110 <= model._american_from_prob(0.5) <= 110)
        self.assertLess(model._american_from_prob(0.80), -200)
        self.assertGreater(model._american_from_prob(0.20), 200)


if __name__ == "__main__":
    unittest.main()

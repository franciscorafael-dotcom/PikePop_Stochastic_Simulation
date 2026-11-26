"""Tests for population and proportion summaries."""

import math
import unittest

from sim.stats import calc_95_ci, calc_pop_avg, calc_pop_std, calc_prop_ci


class PopulationStatisticsTests(unittest.TestCase):
    def test_mean_and_population_standard_deviation(self):
        sample = [[10, 1], [14, 3]]
        self.assertEqual(calc_pop_avg(sample, 0), 12.0)
        self.assertEqual(calc_pop_std(sample, 0), 2.0)

    def test_confidence_interval_uses_population_standard_deviation(self):
        mean, half_width = calc_95_ci([[10], [14]], 0)
        self.assertEqual(mean, 12.0)
        self.assertAlmostEqual(half_width, 1.96 * 2 / math.sqrt(2))

    def test_proportion_wald_interval(self):
        proportion, half_width = calc_prop_ci(30, 100)
        self.assertAlmostEqual(proportion, 0.3)
        self.assertAlmostEqual(half_width, 1.96 * math.sqrt(0.3 * 0.7 / 100))
        self.assertEqual(calc_prop_ci(0, 20), (0.0, 0.0))

    def test_invalid_inputs_raise_value_error(self):
        with self.assertRaises(ValueError):
            calc_pop_avg([], 0)
        for successes, trials in ((0, 0), (-1, 10), (11, 10)):
            with self.subTest(successes=successes, trials=trials):
                with self.assertRaises(ValueError):
                    calc_prop_ci(successes, trials)


if __name__ == "__main__":
    unittest.main()

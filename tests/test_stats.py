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

    def test_proportion_wilson_interval(self):
        proportion, lower, upper = calc_prop_ci(30, 100)
        self.assertAlmostEqual(proportion, 0.3)
        self.assertAlmostEqual(lower, 0.2189, places=4)
        self.assertAlmostEqual(upper, 0.3959, places=4)

    def test_wilson_interval_has_width_when_proportion_is_zero_or_one(self):
        proportion, lower, upper = calc_prop_ci(0, 20)
        self.assertEqual(proportion, 0.0)
        self.assertEqual(lower, 0.0)
        self.assertAlmostEqual(upper, 0.1611, places=4)
        proportion, lower, upper = calc_prop_ci(20, 20)
        self.assertEqual(proportion, 1.0)
        self.assertAlmostEqual(lower, 1 - 0.1611, places=4)
        self.assertEqual(upper, 1.0)

    def test_invalid_inputs_raise_value_error(self):
        with self.assertRaises(ValueError):
            calc_pop_avg([], 0)
        for successes, trials in ((0, 0), (-1, 10), (11, 10)):
            with self.subTest(successes=successes, trials=trials):
                with self.assertRaises(ValueError):
                    calc_prop_ci(successes, trials)


if __name__ == "__main__":
    unittest.main()

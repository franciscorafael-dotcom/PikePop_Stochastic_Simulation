# Tests for the adapted Problem Set 4: pike in the Azibo Reservoir
# Authors: Francisco Veiga (al82066), Marco Maceda (al66694)

"""Deterministic tests of model rules and statistical functions.

Statistical tests use a fixed seed and synthetic z-score pools. These values
are only for checking the implementation and do not represent measurements
from the Azibo Reservoir.
"""

import math
import random
import tempfile
import unittest
from unittest.mock import patch

import ps4


def make_test_pool(seed=12345, size=30):
    """Creates a normalised synthetic pool without relying on external data."""
    generator = random.Random(seed)
    values = [generator.gauss(0, 1) for _ in range(size)]
    mean = sum(values) / size
    standard_deviation = math.sqrt(sum((value - mean) ** 2 for value in values) / size)
    return [(value - mean) / standard_deviation for value in values]


class StatisticsTests(unittest.TestCase):
    """Checks means, dispersion, and confidence intervals."""

    def test_population_statistics(self):
        sample = [[10, 1], [14, 3]]
        self.assertEqual(ps4.calc_pop_avg(sample, 0), 12.0)
        self.assertEqual(ps4.calc_pop_std(sample, 0), 2.0)
        mean, width = ps4.calc_95_ci(sample, 0)
        self.assertEqual(mean, 12.0)
        self.assertAlmostEqual(width, 2.7718585822512662)

    def test_proportion_interval(self):
        proportion, lower, upper = ps4.calc_prop_ci(30, 100)
        self.assertAlmostEqual(proportion, 0.3)
        self.assertAlmostEqual(lower, 0.2189, places=4)
        self.assertAlmostEqual(upper, 0.3959, places=4)
        # Wilson keeps a positive width when no extinctions are observed.
        proportion, lower, upper = ps4.calc_prop_ci(0, 20)
        self.assertEqual((proportion, lower), (0.0, 0.0))
        self.assertAlmostEqual(upper, 0.1611, places=4)

    def test_empty_average_and_invalid_proportion_are_rejected(self):
        with self.assertRaises(ValueError):
            ps4.calc_pop_avg([], 0)
        with self.assertRaises(ValueError):
            ps4.calc_prop_ci(3, 0)


class PikeTests(unittest.TestCase):
    """Checks mortality, maturity, and recruitment rules."""

    def test_age_and_lifetime(self):
        fish = ps4.SimplePike(1.0, 0.0, age=11, max_age=12)
        self.assertFalse(fish.is_killed())
        fish.grow_older()
        self.assertEqual(fish.get_age(), 12)
        self.assertTrue(fish.is_killed())

    def test_default_max_age_is_twelve(self):
        """U9 and U10 with the default max_age, so a wrong default is caught."""
        self.assertTrue(ps4.SimplePike(1.0, 0.0, age=12).is_killed())
        self.assertFalse(ps4.SimplePike(1.0, 0.0, age=11).is_killed())

    def test_mortality_probability_extremes(self):
        self.assertTrue(ps4.SimplePike(0.0, 1.0).is_killed())
        self.assertFalse(ps4.SimplePike(0.0, 0.0).is_killed())

    def test_recruitment_requires_maturity_and_space(self):
        immature = ps4.SimplePike(1.0, 0.0, age=1)
        with self.assertRaises(ps4.NoChildException):
            immature.reproduce(0.0)
        mature = ps4.SimplePike(1.0, 0.0, age=2)
        with self.assertRaises(ps4.NoChildException):
            mature.reproduce(1.0)
        recruit = mature.reproduce(0.0)
        self.assertIsInstance(recruit, ps4.SimplePike)
        self.assertEqual(recruit.get_age(), 0)

    def test_reservoir_updates_mortality_density_and_juveniles(self):
        adult_group = [ps4.SimplePike(1.0, 0.0, age=1) for _ in range(5)]
        reservoir = ps4.Reservoir(adult_group, 10**9)
        self.assertEqual(reservoir.update(), 10)

        juvenile_group = [ps4.SimplePike(1.0, 0.0, age=0) for _ in range(5)]
        juvenile_reservoir = ps4.Reservoir(juvenile_group, 10**9)
        self.assertEqual(juvenile_reservoir.update(), 5)

        dead_reservoir = ps4.Reservoir(
            [ps4.SimplePike(1.0, 1.0, age=2) for _ in range(5)], 10)
        self.assertEqual(dead_reservoir.update(), 0)

        full_reservoir = ps4.Reservoir(
            [ps4.SimplePike(1.0, 0.0, age=3) for _ in range(5)], 5)
        self.assertEqual(full_reservoir.update(), 5)


class BehaviourAndControlTests(unittest.TestCase):
    """Checks behavioural inheritance and optional selective harvesting."""

    def test_behavior_inheritance_and_baseline(self):
        active_parent = ps4.BehavioralPike(1, 0, False, 1, 0, 0, age=2)
        shy_parent = ps4.BehavioralPike(1, 0, True, 1, 0, 0, age=2)
        self.assertFalse(active_parent.reproduce(0).get_shy())
        self.assertTrue(shy_parent.reproduce(0).get_shy())

        baseline_active = ps4.BehavioralPike(1, 0, False, 0, 0, 0, age=2)
        baseline_shy = ps4.BehavioralPike(1, 0, False, 0, 1, 0, age=2)
        self.assertFalse(baseline_active.reproduce(0).get_shy())
        self.assertTrue(baseline_shy.reproduce(0).get_shy())

    def test_shy_reproductive_cost(self):
        shy_fish = ps4.BehavioralPike(1, 0, True, 1, 0, 1, age=2)
        active_fish = ps4.BehavioralPike(1, 0, False, 1, 0, 1, age=2)
        with self.assertRaises(ps4.NoChildException):
            shy_fish.reproduce(0)
        self.assertTrue(active_fish.reproduce(0).get_shy() is False)

    def test_capture_only_happens_when_plan_is_active(self):
        pikes = ([ps4.BehavioralPike(0, 0, False, 0.5, 0.15, 0, age=2)
                  for _ in range(10)]
                 + [ps4.BehavioralPike(0, 0, True, 0.5, 0.15, 0, age=2)
                    for _ in range(10)])
        reservoir = ps4.ManagedReservoir(pikes, 100, 1.0, 0.0)
        self.assertEqual(reservoir.update(), 20)
        reservoir.activate_control_plan()
        self.assertEqual(reservoir.update(), 10)
        self.assertEqual(reservoir.get_shy_pop(), 10)


class EnvironmentalDataTests(unittest.TestCase):
    """Checks volume-series processing and environmental pools."""

    def test_environment_transformations(self):
        self.assertEqual(ps4.env_factor(0), 1.0)
        self.assertEqual(ps4.env_factor(1), 1.25)
        self.assertEqual(ps4.env_factor(-1), 0.75)
        self.assertEqual(ps4.env_factor(-3), 0.5)
        self.assertEqual(ps4.env_factor(3), 1.5)
        standardized = ps4.standardize([2, 4, 6])
        self.assertAlmostEqual(sum(standardized) / len(standardized), 0.0)
        self.assertAlmostEqual(math.sqrt(sum(value ** 2 for value in standardized) / 3), 1.0)
        self.assertEqual(ps4.standardize([5, 5]), [0.0, 0.0])
        self.assertEqual(ps4.tercile_pools(list(range(1, 10))),
                         ([1, 2, 3], [7, 8, 9]))

    def test_spring_index_reads_complete_march_may_pairs(self):
        csv_text = "ano,mes,volume_pct\n2020,3,50\n2020,5,60\n2021,3,70\n"
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                         suffix=".csv") as csv_file:
            csv_file.write(csv_text)
            csv_file.flush()
            self.assertEqual(ps4.load_spring_index(csv_file.name), {2020: 10.0})

    def test_spring_index_accepts_english_headers(self):
        csv_text = "year,month,vol_pct\n2022,3,60\n2022,5,57\n2023,5,80\n"
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                         suffix=".csv") as csv_file:
            csv_file.write(csv_text)
            csv_file.flush()
            self.assertEqual(ps4.load_spring_index(csv_file.name), {2022: -3.0})


class SimulationTests(unittest.TestCase):
    """Confirms trajectory dimensions, including the initial entry at t=0."""

    def test_simulations_return_expected_shapes_without_opening_plots(self):
        with patch.object(ps4, "_plot_one_curve"), patch.object(ps4, "_plot_two_curves"):
            random.seed(7)
            base = ps4.simulation_without_control(2, 4, initial_pop=8)
            self.assertEqual(len(base), 2)
            self.assertEqual([len(trial) for trial in base], [4, 4])
            self.assertTrue(all(trial[0] == 8 for trial in base))

            random.seed(7)
            total, shy = ps4.simulation_with_control(2, [-1.0, 0.0, 1.0],
                                                     num_steps=4, initial_pop=8,
                                                     control_step=2)
            self.assertEqual(len(total), 2)
            self.assertEqual([len(trial) for trial in total], [4, 4])
            self.assertEqual([len(trial) for trial in shy], [4, 4])
            self.assertTrue(all(0 <= shy[i][j] <= total[i][j]
                                for i in range(2) for j in range(4)))

    def test_calibration_returns_candidate_table(self):
        random.seed(0)
        best, table = ps4.fit_birth_prob([0.70, 0.75], target_pop=500,
                                         num_trials=3, num_steps=8)
        self.assertIn(best, [0.70, 0.75])
        self.assertEqual(len(table), 2)
        self.assertTrue(all(len(row) == 3 and row[2] >= 0 for row in table))

    def test_seeded_population_trends_stay_in_reference_bands(self):
        """Uses broad bands to detect regressions without requiring identical trajectories."""
        with patch.object(ps4, "_plot_one_curve"), patch.object(ps4, "_plot_two_curves"):
            random.seed(0)
            baseline = ps4.simulation_without_control()
            self.assertLessEqual(455, ps4.calc_pop_avg(baseline, 29))
            self.assertLessEqual(ps4.calc_pop_avg(baseline, 29), 495)
            self.assertLessEqual(495, ps4.calc_pop_avg(baseline, 59))
            self.assertLessEqual(ps4.calc_pop_avg(baseline, 59), 530)

            unfavourable_pool, favourable_pool = ps4.tercile_pools(make_test_pool())
            for pool, expected_at_29, expected_at_59 in (
                    (favourable_pool, (625, 685), (200, 250)),
                    (unfavourable_pool, (175, 215), (6, 17))):
                random.seed(0)
                totals, shy_counts = ps4.simulation_with_control(50, pool)
                mean_at_29 = ps4.calc_pop_avg(totals, 29)
                mean_at_59 = ps4.calc_pop_avg(totals, 59)
                self.assertLessEqual(expected_at_29[0], mean_at_29)
                self.assertLessEqual(mean_at_29, expected_at_29[1])
                self.assertLessEqual(expected_at_59[0], mean_at_59)
                self.assertLessEqual(mean_at_59, expected_at_59[1])
                self.assertTrue(all(shy_counts[i][59] <= totals[i][59]
                                    for i in range(len(totals))))


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Tests for the baseline and managed simulation orchestration."""

import random
import unittest

from sim.simulation import fit_birth_prob, mean_trajectory, simulation_with_control
from sim.simulation import simulation_without_control


class SimulationTests(unittest.TestCase):
    def test_baseline_returns_trial_by_year_matrix(self):
        random.seed(7)
        results = simulation_without_control(
            num_trials=4, num_steps=6, initial_pop=12, max_pop=1000
        )
        self.assertEqual(len(results), 4)
        self.assertTrue(all(len(trial) == 6 for trial in results))
        self.assertTrue(all(trial[0] == 12 for trial in results))
        self.assertTrue(all(isinstance(population, int)
                            for trial in results for population in trial))

    def test_managed_simulation_returns_total_and_shy_matrices(self):
        random.seed(13)
        total, shy = simulation_with_control(
            num_trials=3,
            env_pool=[-1.0, 0.0, 1.0],
            num_steps=8,
            control_step=4,
            initial_pop=15,
        )
        self.assertEqual(len(total), 3)
        self.assertEqual(len(shy), 3)
        self.assertTrue(all(len(trial) == 8 for trial in total + shy))
        self.assertTrue(all(0 <= shy[i][t] <= total[i][t]
                            for i in range(3) for t in range(8)))

    def test_empty_horizon_and_missing_environment_behaviour(self):
        self.assertEqual(simulation_with_control(2, [], num_steps=0), ([], []))
        with self.assertRaises(ValueError):
            simulation_with_control(1, [], num_steps=2)

    def test_mean_trajectory_and_birth_probability_calibration(self):
        self.assertEqual(mean_trajectory([[2, 4, 6], [4, 6, 8]]), [3.0, 5.0, 7.0])
        self.assertEqual(mean_trajectory([]), [])
        random.seed(2)
        best, table = fit_birth_prob([0.65, 0.75], target_pop=500,
                                     num_trials=2, num_steps=6)
        self.assertIn(best, [0.65, 0.75])
        self.assertEqual(len(table), 2)
        self.assertTrue(all(len(row) == 3 and row[2] >= 0 for row in table))


if __name__ == "__main__":
    unittest.main()

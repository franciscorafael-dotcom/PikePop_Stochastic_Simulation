"""Tests for hydrological CSV loading and environmental transformations."""

import csv
import math
import tempfile
import unittest
from pathlib import Path

from sim.environment import env_factor, load_spring_index, standardize, tercile_pools


class EnvironmentTests(unittest.TestCase):
    def test_loads_both_supported_header_formats_and_skips_incomplete_years(self):
        cases = [
            ("ano,mes,volume_pct\n2020,3,40\n2020,5,55\n2021,3,50\n",
             {2020: 15.0}),
            ("year,month,vol_pct\n2022,3,60\n2022,5,57\n2023,5,80\n",
             {2022: -3.0}),
        ]
        for csv_contents, expected in cases:
            with self.subTest(headers=csv_contents.splitlines()[0]):
                with tempfile.NamedTemporaryFile(mode="w", newline="", suffix=".csv") as file:
                    file.write(csv_contents)
                    file.flush()
                    self.assertEqual(load_spring_index(file.name), expected)

    def test_project_dataset_excludes_1989_and_incomplete_2023(self):
        dataset = Path(__file__).resolve().parents[1] / "data" / "azibo_volume_data_clean.csv"
        spring_index = load_spring_index(dataset)
        self.assertNotIn(1989, spring_index)
        self.assertNotIn(2023, spring_index)
        self.assertIn(2024, spring_index)
        self.assertEqual(len(spring_index), 40)

    def test_standardize_and_constant_series(self):
        scores = standardize([1.0, 2.0, 3.0])
        self.assertAlmostEqual(sum(scores) / len(scores), 0.0)
        self.assertAlmostEqual(math.sqrt(sum(score**2 for score in scores) / 3), 1.0)
        self.assertEqual(standardize([4.0, 4.0]), [0.0, 0.0])
        self.assertEqual(standardize([]), [])

    def test_terciles_and_clipped_environment_factor(self):
        self.assertEqual(tercile_pools(range(1, 10)), ([1, 2, 3], [7, 8, 9]))
        self.assertEqual(tercile_pools([1, 2]), ([], []))
        self.assertEqual(env_factor(0), 1.0)
        self.assertEqual(env_factor(1), 1.25)
        self.assertEqual(env_factor(-3), 0.5)
        self.assertEqual(env_factor(3), 1.5)


if __name__ == "__main__":
    unittest.main()

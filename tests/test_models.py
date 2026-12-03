"""Tests for fish and reservoir model behaviour."""

import random
import unittest
from unittest.mock import patch

from sim.exceptions import NoChildException
from sim.models import BehavioralPike, ManagedReservoir, Reservoir, SimplePike


class SimplePikeTests(unittest.TestCase):
    def test_age_and_senescence(self):
        pike = SimplePike(0.5, 0.0, age=2, max_age=3)
        self.assertEqual(pike.get_age(), 2)
        pike.grow_older()
        self.assertEqual(pike.get_age(), 3)
        self.assertTrue(pike.is_killed())

    def test_default_max_age_is_twelve(self):
        # U9 and U10: uses the default max_age, so a wrong default is caught.
        self.assertTrue(SimplePike(0.5, 0.0, age=12).is_killed())
        self.assertFalse(SimplePike(0.5, 0.0, age=11).is_killed())
        self.assertTrue(BehavioralPike(0.5, 0.0, False, 0.5, 0.15, 0.15,
                                       age=12).is_killed())

    def test_natural_mortality_probability_limits(self):
        self.assertFalse(SimplePike(0.5, 0.0).is_killed())
        self.assertTrue(SimplePike(0.5, 1.0).is_killed())

    def test_recruitment_requires_maturity_and_available_capacity(self):
        immature = SimplePike(1.0, 0.0, age=1, maturity_age=2)
        with self.assertRaises(NoChildException):
            immature.reproduce(0.0)

        mature = SimplePike(1.0, 0.0, age=2)
        with self.assertRaises(NoChildException):
            mature.reproduce(1.0)
        recruit = mature.reproduce(0.0)
        self.assertIsInstance(recruit, SimplePike)
        self.assertEqual(recruit.get_age(), 0)


class ReservoirTests(unittest.TestCase):
    def test_update_mortality_density_ageing_and_recruits(self):
        random.seed(11)
        mature_fish = [SimplePike(1.0, 0.0, age=1) for _ in range(5)]
        reservoir = Reservoir(mature_fish, max_pop=10**9)
        self.assertEqual(reservoir.update(), 10)
        self.assertEqual(sum(pike.get_age() == 0 for pike in reservoir.pikes), 5)

        juveniles = [SimplePike(1.0, 0.0, age=0) for _ in range(5)]
        juvenile_reservoir = Reservoir(juveniles, max_pop=10**9)
        self.assertEqual(juvenile_reservoir.update(), 5)

        full = Reservoir([SimplePike(1.0, 0.0, age=3) for _ in range(5)], max_pop=5)
        self.assertEqual(full.update(), 5)

    def test_all_fish_can_die(self):
        reservoir = Reservoir([SimplePike(1.0, 1.0, age=3) for _ in range(4)], 10)
        self.assertEqual(reservoir.update(), 0)


class BehavioralPikeTests(unittest.TestCase):
    def test_inheritance_and_baseline_shyness_draws(self):
        active_parent = BehavioralPike(1, 0, False, 1, 0, 0, age=2)
        with patch("sim.models.random.random", side_effect=[0.0, 0.0]):
            child = active_parent.reproduce(0)
        self.assertFalse(child.get_shy())

        parent = BehavioralPike(1, 0, False, 0, 1, 0, age=2)
        with patch("sim.models.random.random", side_effect=[0.0, 0.5, 0.0]):
            child = parent.reproduce(0)
        self.assertTrue(child.get_shy())

    def test_shy_cost_can_prevent_recruitment(self):
        shy = BehavioralPike(1, 0, True, 1, 0, 1, age=2)
        with self.assertRaises(NoChildException):
            shy.reproduce(0)
        # U17, second part: the cost applies only to shy fish.
        active = BehavioralPike(1, 0, False, 1, 0, 1, age=2)
        child = active.reproduce(0)
        self.assertIsInstance(child, BehavioralPike)
        self.assertFalse(child.get_shy())


class ManagedReservoirTests(unittest.TestCase):
    def test_capture_is_inactive_until_plan_is_activated(self):
        pikes = ([BehavioralPike(0, 0, False, 0.5, 0.15, 0, age=2) for _ in range(10)]
                 + [BehavioralPike(0, 0, True, 0.5, 0.15, 0, age=2) for _ in range(10)])
        reservoir = ManagedReservoir(pikes, 100, capture_prob_active=1.0,
                                     capture_prob_shy=0.0)
        with patch("sim.models.random.random", return_value=0.5):
            self.assertEqual(reservoir.update(), 20)
            reservoir.activate_control_plan()
            self.assertEqual(reservoir.update(), 10)
        self.assertEqual(reservoir.get_shy_pop(), 10)


if __name__ == "__main__":
    unittest.main()

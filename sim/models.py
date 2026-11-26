"""Fish and reservoir classes for the Azibo pike population model."""

import random

from .exceptions import NoChildException


class SimplePike:
    """A pike without an explicit behavioural profile."""

    def __init__(self, birth_prob, death_prob, age=0, maturity_age=2, max_age=15):
        self.birth_prob = birth_prob
        self.death_prob = death_prob
        self.age = age
        self.maturity_age = maturity_age
        self.max_age = max_age

    def get_age(self):
        """Return the fish's current age in years."""
        return self.age

    def grow_older(self):
        """Advance the fish's age by one year."""
        self.age += 1

    def is_killed(self):
        """Apply maximum-age mortality, otherwise draw natural mortality."""
        if self.age >= self.max_age:
            return True
        return random.random() < self.death_prob

    def reproduce(self, pop_density, env_factor=1.0):
        """Attempt to produce one recruit, subject to maturity and conditions."""
        if self.age < self.maturity_age:
            raise NoChildException
        recruitment_probability = self.birth_prob * (1.0 - pop_density) * env_factor
        recruitment_probability = min(1.0, max(0.0, recruitment_probability))
        if random.random() < recruitment_probability:
            return SimplePike(self.birth_prob, self.death_prob, 0,
                              self.maturity_age, self.max_age)
        raise NoChildException


class Reservoir:
    """A pike population subject to annual mortality and recruitment."""

    def __init__(self, pikes, max_pop):
        self.pikes = list(pikes)
        self.max_pop = max_pop

    def get_total_pop(self):
        """Return the current number of fish."""
        return len(self.pikes)

    def update(self, env_factor=1.0):
        """Apply mortality, density dependence, ageing, and reproduction."""
        survivors = [pike for pike in self.pikes if not pike.is_killed()]
        density = len(survivors) / self.max_pop if self.max_pop else 0.0
        recruits = []
        for pike in survivors:
            pike.grow_older()
            try:
                recruits.append(pike.reproduce(density, env_factor))
            except NoChildException:
                pass
        # Recruits are appended after all parents and do not age this year.
        self.pikes = survivors + recruits
        return self.get_total_pop()


class BehavioralPike(SimplePike):
    """An active or shy pike whose behavioural profile can be inherited."""

    def __init__(self, birth_prob, death_prob, shy, inherit_prob, p_shy_base,
                 shy_cost, age=0, maturity_age=2, max_age=12):
        super().__init__(birth_prob, death_prob, age, maturity_age, max_age)
        self.shy = bool(shy)
        self.inherit_prob = inherit_prob
        self.p_shy_base = p_shy_base
        self.shy_cost = shy_cost

    def get_shy(self):
        """Return whether this fish has the shy profile."""
        return self.shy

    def reproduce(self, pop_density, env_factor=1.0):
        """Produce a recruit and assign its behavioural profile."""
        if self.age < self.maturity_age:
            raise NoChildException
        cost_factor = 1.0 - self.shy_cost if self.shy else 1.0
        recruitment_probability = (self.birth_prob * (1.0 - pop_density)
                                  * env_factor * cost_factor)
        recruitment_probability = min(1.0, max(0.0, recruitment_probability))
        if random.random() >= recruitment_probability:
            raise NoChildException
        if random.random() < self.inherit_prob:
            child_is_shy = self.shy
        else:
            child_is_shy = random.random() < self.p_shy_base
        return BehavioralPike(
            self.birth_prob, self.death_prob, child_is_shy, self.inherit_prob,
            self.p_shy_base, self.shy_cost, age=0,
            maturity_age=self.maturity_age, max_age=self.max_age)


class ManagedReservoir(Reservoir):
    """A reservoir with optional selective capture of surviving pike."""

    def __init__(self, pikes, max_pop, capture_prob_active, capture_prob_shy):
        super().__init__(pikes, max_pop)
        self.capture_prob_active = capture_prob_active
        self.capture_prob_shy = capture_prob_shy
        self.control_active = False

    def activate_control_plan(self):
        """Activate capture for this and all subsequent updates."""
        self.control_active = True

    def get_shy_pop(self):
        """Return the number of shy fish in the current population."""
        return sum(pike.get_shy() for pike in self.pikes)

    def update(self, env_factor=1.0):
        """Apply mortality, optional capture, density dependence, and recruitment."""
        survivors = [pike for pike in self.pikes if not pike.is_killed()]
        if self.control_active:
            uncaptured = []
            for pike in survivors:
                probability = (self.capture_prob_shy if pike.get_shy()
                               else self.capture_prob_active)
                if random.random() >= probability:
                    uncaptured.append(pike)
            survivors = uncaptured

        density = len(survivors) / self.max_pop if self.max_pop else 0.0
        recruits = []
        for pike in survivors:
            pike.grow_older()
            try:
                recruits.append(pike.reproduce(density, env_factor))
            except NoChildException:
                pass
        self.pikes = survivors + recruits
        return self.get_total_pop()

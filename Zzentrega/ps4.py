# Problem Set 4: pike population dynamics in the Azibo Reservoir
# Authors: Francisco Veiga (al82066), Marco Maceda (al66694)

"""Stochastic simulation of pike and selective harvesting in the Azibo Reservoir.

The code follows the rules and random-draw order described in PROBLEM_SET.md.
Each update represents one year. Importing this module does not run simulations
or open plots, so it can be used by the test suite.
"""

import csv
import math
import random
import matplotlib.pyplot as plt


class NoChildException(Exception):
    """Indicates that a fish did not produce a recruit during this annual step."""


def _plot_one_curve(x_values, y_values, x_label, y_label, title):
    """Plots a mean curve with the given labels and title. The caller is responsible for showing or saving the figure."""
    plt.figure()
    plt.plot(x_values, y_values)
    plt.xlabel(x_label)
    plt.ylabel(y_label)
    plt.title(title)
    plt.tight_layout()
    plt.show()


def _plot_two_curves(x_values, y_values_one, y_values_two, name_one, name_two,
                     x_label, y_label, title):
    """Plots the total population and shy subpopulation on the same chart."""

    plt.figure()
    plt.plot(x_values, y_values_one, label=name_one)
    plt.plot(x_values, y_values_two, label=name_two)
    plt.xlabel(x_label)
    plt.ylabel(y_label)
    plt.title(title)
    plt.legend()
    plt.tight_layout()
    plt.show()


class SimplePike:
    """A pike without an explicit behavioural profile."""

    def __init__(self, birth_prob, death_prob, age=0, maturity_age=2, max_age=12):
        self.birth_prob = birth_prob
        self.death_prob = death_prob
        self.age = age
        self.maturity_age = maturity_age
        self.max_age = max_age

    def get_age(self):
        """Returns the fish's current age in years."""
        return self.age

    def grow_older(self):
        """Advances the fish's age by one year."""
        self.age += 1

    def is_killed(self):
        """Applies senescence or, otherwise, one mortality draw."""
        if self.age >= self.max_age:
            return True
        return random.random() < self.death_prob

    def reproduce(self, pop_density, env_factor=1.0):
        ## env_factor represents the hydrological conditions during spring
        #if env_fator <1, it reduces the probability of recruitment
        #if env_fator >1, it increases the probability of recruitment
        #if env_factor = 1, it is neutral
        """Attempts to produce a recruit, subject to maturity and density.

        Immature fish do not consume random draws. The probability is clipped
        to [0, 1] so behaviour remains defined for boundary inputs.
        """
        if self.age < self.maturity_age: #cannot reproduce if not mature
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
        """Returns the current number of pike."""
        return len(self.pikes)

    def update(self, env_factor=1.0): 
        """Runs mortality, density calculation, ageing, and reproduction.

        Density is calculated after mortality and before reproduction. Recruits
        are appended at the end, so they do not age during this year.
        """
        survivors = [pike for pike in self.pikes if not pike.is_killed()]
        density = len(survivors) / self.max_pop if self.max_pop else 0.0
        recruits = []
        for pike in survivors:
            pike.grow_older()
            try:
                recruits.append(pike.reproduce(density, env_factor))
            except NoChildException:
                pass
        self.pikes = survivors + recruits #the survivors plus the ones that were born this year
        return self.get_total_pop()


def simulation_without_control(num_trials=50, num_steps=60, birth_prob=0.75,
                               death_prob=0.25, max_pop=1000, initial_pop=100):
    """Runs trials without harvesting and records population from t=0 to t=N-1."""
    populations = []
    for _ in range(num_trials):
        pikes = [SimplePike(birth_prob, death_prob, age=2) for _ in range(initial_pop)]
        reservoir = Reservoir(pikes, max_pop)
        trial = [reservoir.get_total_pop()]
        for _ in range(1, num_steps):
            trial.append(reservoir.update())
        populations.append(trial)
    if populations:
        means = [calc_pop_avg(populations, step) for step in range(num_steps)]
        _plot_one_curve(range(num_steps), means, "Ano", "Número de lúcios",
                        "Dinâmica populacional sem controlo")
    return populations



def calc_pop_avg(populations, t):
    """Calculates the mean population across trials at time t."""
    if not populations:
        raise ValueError("É necessária pelo menos uma simulação para calcular a média.")
    return sum(trial[t] for trial in populations) / len(populations)


def calc_pop_std(populations, t):
    """Calculates the population standard deviation (divisor n), without numpy.std."""
    mean = calc_pop_avg(populations, t)
    return math.sqrt(sum((trial[t] - mean) ** 2 for trial in populations)
                     / len(populations))


def calc_95_ci(populations, t):
    """Returns (mean, half-width) of the approximate 95% normal interval."""
    mean = calc_pop_avg(populations, t)
    standard_error = calc_pop_std(populations, t) / math.sqrt(len(populations))
    return mean, 1.96 * standard_error


def calc_prop_ci(successes, n, z=1.96):
    """Returns (proportion, lower, upper) of the 95% Wilson interval.

    Unlike the Wald interval, it is not symmetric around the proportion and
    does not collapse to zero width when successes is 0 or n.
    """
    if n <= 0 or successes < 0 or successes > n:
        raise ValueError("Use n > 0 e 0 <= successes <= n.")
    proportion = successes / n
    z_squared = z * z
    denominator = 1.0 + z_squared / n
    centre = (proportion + z_squared / (2 * n)) / denominator
    half_width = (z / denominator) * math.sqrt(
        proportion * (1.0 - proportion) / n + z_squared / (4 * n * n))
    lower = max(0.0, centre - half_width)
    upper = min(1.0, centre + half_width)
    return proportion, lower, upper


def load_spring_index(filename):
    """Reads a year/month/volume_pct CSV and calculates May minus March per year.

    Repeated monthly values are replaced by the last value found; incomplete or
    non-numeric rows are ignored.
    """
    monthly_values = {}
    with open(filename, newline="", encoding="utf-8-sig") as csv_file:
        for row in csv.DictReader(csv_file):
            try:
                # Accepts Portuguese (ano,mes,volume_pct) or English
                # (year,month,vol_pct) headers.
                year = int(row.get("ano", row.get("year")))
                month = int(row.get("mes", row.get("month")))
                volume_percent = float(row.get("volume_pct", row.get("vol_pct")))
            except (TypeError, ValueError):
                continue
            monthly_values.setdefault(year, {})[month] = volume_percent
    return {year: months[5] - months[3]
            for year, months in monthly_values.items() if 3 in months and 5 in months}


def standardize(values):
    """Converts values to z-scores using the population standard deviation.

    A constant series has no standardisable variation, so this returns zeros.
    """
    values = list(values)
    if not values:
        return []
    mean = sum(values) / len(values)
    standard_deviation = math.sqrt(sum((value - mean) ** 2 for value in values)
                                   / len(values))
    if standard_deviation == 0:
        return [0.0 for _ in values]
    return [(value - mean) / standard_deviation for value in values]


def tercile_pools(z):
    """Returns the lower and upper terciles in ascending order."""
    sorted_values = sorted(z)
    tercile_size = len(sorted_values) // 3
    if tercile_size == 0:
        return [], []
    return sorted_values[:tercile_size], sorted_values[-tercile_size:]


def env_factor(z, gamma=0.25, lo=0.5, hi=1.5):
    """Calculates the hydrological effect, clipped to the [lo, hi] interval."""
    return min(hi, max(lo, 1.0 + gamma * z))


def fit_birth_prob(candidates, target_pop=500, num_trials=30, num_steps=60):
    """Chooses the birth_prob whose mean final population is closest to the target.

    Each trial is measured by the mean of its last ten observations (or all
    observations if there are fewer than ten). This statistical function avoids
    plotting so calibration can be repeated over candidate grids.
    """
    results = []
    for candidate in candidates:
        trial_populations = _simulate_without_control_data(
            num_trials, num_steps, candidate, 0.25, 1000, 100)
        if not trial_populations:
            raise ValueError("num_trials tem de ser positivo.")
        tail_length = min(10, num_steps)
        tail_means = [sum(trial[-tail_length:]) / tail_length for trial in trial_populations]
        mean_population = sum(tail_means) / len(tail_means)
        results.append((candidate, mean_population, abs(mean_population - target_pop)))
    if not results:
        raise ValueError("Fornece pelo menos um birth_prob candidato.")
    best_candidate = min(results, key=lambda result: result[2])[0]
    return best_candidate, results


def _simulate_without_control_data(num_trials, num_steps, birth_prob, death_prob,
                                   max_pop, initial_pop):
    """Internal version of the baseline trial, without plotting."""
    populations = []
    for _ in range(num_trials):
        reservoir = Reservoir(
            [SimplePike(birth_prob, death_prob, age=2) for _ in range(initial_pop)], max_pop)
        trial = [reservoir.get_total_pop()]
        for _ in range(1, num_steps):
            trial.append(reservoir.update())
        populations.append(trial)
    return populations


class BehavioralPike(SimplePike):
    """An active or shy pike with probabilistic inheritance of behaviour."""

    def __init__(self, birth_prob, death_prob, shy, inherit_prob, p_shy_base,
                 shy_cost, age=0, maturity_age=2, max_age=12):
        super().__init__(birth_prob, death_prob, age, maturity_age, max_age)
        self.shy = bool(shy)
        self.inherit_prob = inherit_prob
        self.p_shy_base = p_shy_base
        self.shy_cost = shy_cost

    def get_shy(self):
        """Returns True if the individual has the shy profile."""
        return self.shy

    def reproduce(self, pop_density, env_factor=1.0):
        """Reproduces and assigns a profile to the offspring using inheritance.

        First draw reproductive success. If the fish reproduces, draw
        inheritance; if the trait is not inherited, draw from the baseline shy
        frequency. The reproductive cost applies only to shy parents.
        """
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
    """A reservoir where an intervention can capture surviving fish."""

    def __init__(self, pikes, max_pop, capture_prob_active, capture_prob_shy):
        super().__init__(pikes, max_pop)
        self.capture_prob_active = capture_prob_active
        self.capture_prob_shy = capture_prob_shy
        self.control_active = False

    def activate_control_plan(self):
        """Activates harvesting for this year and all subsequent years."""
        self.control_active = True

    def get_shy_pop(self):
        """Counts shy individuals in the current population."""
        return sum(pike.get_shy() for pike in self.pikes)

    def update(self, env_factor=1.0):
        """Applies mortality, optional harvesting, density, and recruitment."""
        survivors = [pike for pike in self.pikes if not pike.is_killed()]
        if self.control_active:
            uncaptured = []
            for pike in survivors:
                capture_probability = (self.capture_prob_shy if pike.get_shy()
                                      else self.capture_prob_active)
                if random.random() >= capture_probability:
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


def simulation_with_control(num_trials, env_pool, num_steps=60, control_step=30,
                            birth_prob=0.75, death_prob=0.25, max_pop=1000,
                            initial_pop=100, inherit_prob=0.5, p_shy_base=0.15,
                            shy_cost=0.15, capture_prob_active=0.15,
                            capture_prob_shy=0.03, gamma=0.25, drawdown_factor=1.0):
    """Simulates total and shy populations under environmental conditions and harvesting.

    Entry zero contains the initial state. Harvesting starts at the update
    whose index is control_step. drawdown_factor also affects recruitment from
    that update onward, as described in the Problem 7 extension.
    """
    if num_steps < 1:
        return [], []
    if not env_pool:
        raise ValueError("env_pool tem de conter pelo menos um z-score.")
    total_populations = []
    shy_populations = []
    for _ in range(num_trials):
        initial_pikes = [
            BehavioralPike(birth_prob, death_prob, random.random() < p_shy_base,
                           inherit_prob, p_shy_base, shy_cost, age=2)
            for _ in range(initial_pop)
        ]
        reservoir = ManagedReservoir(initial_pikes, max_pop,
                                     capture_prob_active, capture_prob_shy)
        total_trial = [reservoir.get_total_pop()]
        shy_trial = [reservoir.get_shy_pop()]
        for step in range(1, num_steps):
            if step == control_step:
                reservoir.activate_control_plan()
            environment_z = random.choice(env_pool)
            current_environment = env_factor(environment_z, gamma)
            if step >= control_step:
                current_environment *= drawdown_factor
            reservoir.update(current_environment)
            total_trial.append(reservoir.get_total_pop())
            shy_trial.append(reservoir.get_shy_pop())
        total_populations.append(total_trial)
        shy_populations.append(shy_trial)
    if total_populations:
        total_means = [calc_pop_avg(total_populations, step) for step in range(num_steps)]
        shy_means = [calc_pop_avg(shy_populations, step) for step in range(num_steps)]
        _plot_two_curves(range(num_steps), total_means, shy_means,
                         "População total", "Lúcios tímidos", "Ano", "Número de lúcios",
                         "Lúcios no Azibo: efeito do plano de captura")
    return total_populations, shy_populations


if __name__ == "__main__":
    # The real data series is not bundled with this code; provide its path explicitly.
    # Example: python Zzentrega/ps4.py path/to/azibo_monthly_volume.csv
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", nargs="?", help="CSV real com ano,mes,volume_pct")
    arguments = parser.parse_args()

    base_populations = simulation_without_control()
    print("IC 95% sem controlo em t=29:", calc_95_ci(base_populations, 29))
    print("IC 95% sem controlo em t=59:", calc_95_ci(base_populations, 59))
    if arguments.csv_file:
        spring_index = load_spring_index(arguments.csv_file)
        standardized_index = standardize(spring_index.values())
        unfavourable_pool, favourable_pool = tercile_pools(standardized_index)
        if unfavourable_pool and favourable_pool:
            simulation_with_control(50, favourable_pool)
            simulation_with_control(50, unfavourable_pool)

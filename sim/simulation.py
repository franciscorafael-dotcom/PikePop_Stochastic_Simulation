"""Simulation routines for baseline and managed Azibo pike populations."""

import random

from .environment import env_factor
from .models import BehavioralPike, ManagedReservoir, Reservoir, SimplePike
from .stats import calc_pop_avg


def simulation_without_control(num_trials=50, num_steps=60, birth_prob=0.75,
                               death_prob=0.25, max_pop=1000, initial_pop=100):
    """Run baseline trials and return ``populations[trial][time]``.

    The initial population is recorded at time zero. No plotting is performed,
    allowing this function to be called from tests, scripts, and API handlers.
    """
    populations = []
    for _ in range(num_trials):
        reservoir = Reservoir(
            [SimplePike(birth_prob, death_prob, age=2) for _ in range(initial_pop)],
            max_pop,
        )
        trial = [reservoir.get_total_pop()]
        for _ in range(1, num_steps):
            trial.append(reservoir.update())
        populations.append(trial[:num_steps])
    return populations


def _simulate_without_control_data(num_trials, num_steps, birth_prob, death_prob,
                                   max_pop, initial_pop):
    """Run baseline trials without any presentation or plotting side effects."""
    return simulation_without_control(
        num_trials=num_trials,
        num_steps=num_steps,
        birth_prob=birth_prob,
        death_prob=death_prob,
        max_pop=max_pop,
        initial_pop=initial_pop,
    )


def fit_birth_prob(candidates, target_pop=500, num_trials=30, num_steps=60):
    """Choose the candidate birth probability closest to a target plateau.

    For each candidate, score the mean of the final ten time points (or all
    available points for shorter simulations). Returns the selected candidate
    and a table of ``(candidate, mean_population, absolute_error)`` rows.
    """
    candidates = list(candidates)
    if not candidates:
        raise ValueError("At least one birth probability candidate is required.")
    if num_trials <= 0:
        raise ValueError("num_trials must be positive.")
    if num_steps <= 0:
        raise ValueError("num_steps must be positive.")

    results = []
    for candidate in candidates:
        trials = _simulate_without_control_data(
            num_trials, num_steps, candidate, 0.25, 1000, 100
        )
        tail_length = min(10, num_steps)
        trial_means = [sum(trial[-tail_length:]) / tail_length for trial in trials]
        mean_population = sum(trial_means) / len(trial_means)
        results.append((candidate, mean_population, abs(mean_population - target_pop)))
    best_candidate = min(results, key=lambda result: result[2])[0]
    return best_candidate, results


def simulation_with_control(num_trials, env_pool, num_steps=60, control_step=30,
                            birth_prob=0.75, death_prob=0.25, max_pop=1000,
                            initial_pop=100, inherit_prob=0.5, p_shy_base=0.15,
                            shy_cost=0.15, capture_prob_active=0.15,
                            capture_prob_shy=0.03, gamma=0.25,
                            drawdown_factor=1.0):
    """Run managed trials and return total and shy population trajectories.

    Capture and drawdown begin at ``control_step``. Environment z-scores are
    sampled with replacement from ``env_pool`` once per trial-year.
    """
    if num_steps <= 0:
        return [], []
    if not env_pool:
        raise ValueError("env_pool must contain at least one z-score.")

    total_populations = []
    shy_populations = []
    for _ in range(num_trials):
        initial_pikes = [
            BehavioralPike(
                birth_prob,
                death_prob,
                random.random() < p_shy_base,
                inherit_prob,
                p_shy_base,
                shy_cost,
                age=2,
            )
            for _ in range(initial_pop)
        ]
        reservoir = ManagedReservoir(
            initial_pikes, max_pop, capture_prob_active, capture_prob_shy
        )
        total_trial = [reservoir.get_total_pop()]
        shy_trial = [reservoir.get_shy_pop()]

        for step in range(1, num_steps):
            if step == control_step:
                reservoir.activate_control_plan()
            spring_z = random.choice(env_pool)
            current_env_factor = env_factor(spring_z, gamma)
            if step >= control_step:
                current_env_factor *= drawdown_factor
            reservoir.update(current_env_factor)
            total_trial.append(reservoir.get_total_pop())
            shy_trial.append(reservoir.get_shy_pop())

        total_populations.append(total_trial)
        shy_populations.append(shy_trial)
    return total_populations, shy_populations


def mean_trajectory(populations):
    """Return the across-trial mean at every time point."""
    if not populations:
        return []
    return [calc_pop_avg(populations, step) for step in range(len(populations[0]))]

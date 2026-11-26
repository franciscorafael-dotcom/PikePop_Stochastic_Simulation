"""Statistical summaries for trial-by-time population arrays."""

import math


def calc_pop_avg(populations, t):
    """Return the mean population across trials at time index ``t``."""
    if not populations:
        raise ValueError("At least one trial is required to calculate a mean.")
    return sum(trial[t] for trial in populations) / len(populations)


def calc_pop_std(populations, t):
    """Return the population standard deviation at time index ``t`` (divisor n)."""
    mean = calc_pop_avg(populations, t)
    return math.sqrt(sum((trial[t] - mean) ** 2 for trial in populations)
                     / len(populations))


def calc_95_ci(populations, t):
    """Return the mean and normal-approximation 95% confidence half-width."""
    mean = calc_pop_avg(populations, t)
    standard_error = calc_pop_std(populations, t) / math.sqrt(len(populations))
    return mean, 1.96 * standard_error


def calc_prop_ci(successes, n):
    """Return a proportion and its Wald 95% confidence half-width."""
    if n <= 0 or successes < 0 or successes > n:
        raise ValueError("Use n > 0 and 0 <= successes <= n.")
    proportion = successes / n
    width = 1.96 * math.sqrt(proportion * (1.0 - proportion) / n)
    return proportion, width

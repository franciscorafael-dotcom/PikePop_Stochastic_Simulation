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


def calc_prop_ci(successes, n, z=1.96):
    """Return a proportion and its Wilson 95% confidence interval.

    Returns ``(proportion, lower, upper)``. Unlike the Wald interval, the
    Wilson interval is not symmetric around the proportion and does not
    collapse to zero width when ``successes`` is 0 or ``n``.
    """
    if n <= 0 or successes < 0 or successes > n:
        raise ValueError("Use n > 0 and 0 <= successes <= n.")
    proportion = successes / n
    z_squared = z * z
    denominator = 1.0 + z_squared / n
    centre = (proportion + z_squared / (2 * n)) / denominator
    half_width = (z / denominator) * math.sqrt(
        proportion * (1.0 - proportion) / n + z_squared / (4 * n * n)
    )
    lower = max(0.0, centre - half_width)
    upper = min(1.0, centre + half_width)
    return proportion, lower, upper

"""Read and transform hydrological data used by the recruitment model."""

import csv
import math


def load_spring_index(filename):
    """Return annual May-minus-March stored-volume percentage changes.

    Accepts both Portuguese headers (``ano,mes,volume_pct``) and the English
    headers written by the preparation script (``year,month,vol_pct``). Years
    without both March and May observations are omitted. If a month appears
    more than once, the last row in the file is used.
    """
    monthly_values = {}
    with open(filename, newline="", encoding="utf-8-sig") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            try:
                year_value = row.get("ano", row.get("year"))
                month_value = row.get("mes", row.get("month"))
                volume_value = row.get("volume_pct", row.get("vol_pct"))
                year = int(year_value)
                month = int(month_value)
                volume_percent = float(volume_value)
            except (TypeError, ValueError):
                continue
            monthly_values.setdefault(year, {})[month] = volume_percent

    return {
        year: months[5] - months[3]
        for year, months in monthly_values.items()
        if 3 in months and 5 in months
    }


def standardize(values):
    """Return z-scores using the population standard deviation.

    Empty input produces an empty list; a constant series produces zero scores.
    """
    values = list(values)
    if not values:
        return []
    mean = sum(values) / len(values)
    standard_deviation = math.sqrt(
        sum((value - mean) ** 2 for value in values) / len(values)
    )
    if standard_deviation == 0:
        return [0.0 for _ in values]
    return [(value - mean) / standard_deviation for value in values]


def tercile_pools(z_scores):
    """Return the lower and upper terciles of the supplied z-scores."""
    sorted_values = sorted(z_scores)
    tercile_size = len(sorted_values) // 3
    if tercile_size == 0:
        return [], []
    return sorted_values[:tercile_size], sorted_values[-tercile_size:]


def env_factor(z_score, gamma=0.25, lo=0.5, hi=1.5):
    """Convert a standardised spring index into a bounded recruitment factor."""
    return min(hi, max(lo, 1.0 + gamma * z_score))

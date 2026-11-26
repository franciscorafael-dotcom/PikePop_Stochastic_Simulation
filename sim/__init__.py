"""Reusable simulation package for pike population dynamics."""

from .environment import env_factor, load_spring_index, standardize, tercile_pools
from .exceptions import NoChildException
from .models import BehavioralPike, ManagedReservoir, Reservoir, SimplePike
from .simulation import (
    fit_birth_prob,
    mean_trajectory,
    simulation_with_control,
    simulation_without_control,
)
from .stats import calc_95_ci, calc_pop_avg, calc_pop_std, calc_prop_ci

__all__ = [
    "BehavioralPike",
    "ManagedReservoir",
    "NoChildException",
    "Reservoir",
    "SimplePike",
    "calc_95_ci",
    "calc_pop_avg",
    "calc_pop_std",
    "calc_prop_ci",
    "env_factor",
    "fit_birth_prob",
    "load_spring_index",
    "mean_trajectory",
    "simulation_with_control",
    "simulation_without_control",
    "standardize",
    "tercile_pools",
]

"""Validated request and response models for the simulation API."""

from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    service: str


class SpringObservation(BaseModel):
    year: int
    spring_change_pct_points: float
    standardized_index: float


class EnvironmentResponse(BaseModel):
    observations: list[SpringObservation]
    favourable_pool: list[float]
    unfavourable_pool: list[float]


class SimulationRequest(BaseModel):
    # Limits match the dashboard controls and keep each request fast.
    num_trials: int = Field(default=50, ge=1, le=200)
    num_steps: int = Field(default=60, ge=1, le=120)
    birth_prob: float = Field(default=0.75, ge=0, le=1)
    death_prob: float = Field(default=0.25, ge=0, le=1)
    max_pop: int = Field(default=1000, ge=1, le=5000)
    initial_pop: int = Field(default=100, ge=0, le=5000)
    include_trajectories: bool = Field(
        default=False,
        description="Also return every trial's raw trajectory (large response).",
    )


class ManagedSimulationRequest(SimulationRequest):
    scenario: Literal["favourable", "unfavourable", "all"] = "all"
    control_step: int = Field(default=30, ge=0)
    inherit_prob: float = Field(default=0.5, ge=0, le=1)
    p_shy_base: float = Field(default=0.15, ge=0, le=1)
    shy_cost: float = Field(default=0.15, ge=0, le=1)
    capture_prob_active: float = Field(default=0.15, ge=0, le=1)
    capture_prob_shy: float = Field(default=0.03, ge=0, le=1)
    gamma: float = Field(default=0.25, ge=0)
    drawdown_factor: float = Field(default=1.0, ge=0)


class ConfidenceSeries(BaseModel):
    mean: list[float]
    lower_95: list[float]
    upper_95: list[float]


class BaselineSimulationResponse(BaseModel):
    num_trials: int
    num_steps: int
    populations: list[list[int]] | None = None
    population: ConfidenceSeries


class ManagedSimulationResponse(BaseModel):
    scenario: str
    num_trials: int
    num_steps: int
    populations: list[list[int]] | None = None
    shy_populations: list[list[int]] | None = None
    population: ConfidenceSeries
    shy_population: ConfidenceSeries
    extinction_probability: float
    extinction_ci95_lower: float
    extinction_ci95_upper: float

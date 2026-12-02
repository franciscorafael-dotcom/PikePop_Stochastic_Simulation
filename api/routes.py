"""HTTP routes for environmental data and pike population simulations."""

from pathlib import Path

from fastapi import APIRouter, HTTPException

from sim.environment import load_spring_index, standardize, tercile_pools
from sim.simulation import simulation_with_control, simulation_without_control
from sim.stats import calc_95_ci, calc_prop_ci

from .schemas import (
    BaselineSimulationResponse,
    ConfidenceSeries,
    EnvironmentResponse,
    HealthResponse,
    ManagedSimulationRequest,
    ManagedSimulationResponse,
    SimulationRequest,
    SpringObservation,
)


router = APIRouter()
DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "azibo_volume_data_clean.csv"


def _read_environment():
    """Load and standardise the project's spring-volume series."""
    if not DATA_FILE.exists():
        raise HTTPException(
            status_code=503,
            detail=f"Environmental dataset not found: {DATA_FILE.name}",
        )
    spring_index = load_spring_index(DATA_FILE)
    if not spring_index:
        raise HTTPException(
            status_code=422,
            detail="The dataset contains no years with both March and May values.",
        )
    years = sorted(spring_index)
    z_scores = standardize(spring_index[year] for year in years)
    return spring_index, years, z_scores


def _confidence_series(populations):
    """Build mean and pointwise 95% confidence bounds for each time step."""
    if not populations:
        return ConfidenceSeries(mean=[], lower_95=[], upper_95=[])
    means = []
    lower_bounds = []
    upper_bounds = []
    for step in range(len(populations[0])):
        mean, half_width = calc_95_ci(populations, step)
        means.append(mean)
        lower_bounds.append(max(0.0, mean - half_width))
        upper_bounds.append(mean + half_width)
    return ConfidenceSeries(mean=means, lower_95=lower_bounds, upper_95=upper_bounds)


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health_check():
    """Report whether the API process is responding."""
    return HealthResponse(status="ok", service="azibo-pike-simulation")


@router.get("/environment", response_model=EnvironmentResponse, tags=["environment"])
def get_environment():
    """Return observed spring changes and favourable/unfavourable z-score pools."""
    spring_index, years, z_scores = _read_environment()
    unfavourable, favourable = tercile_pools(z_scores)
    observations = [
        SpringObservation(
            year=year,
            spring_change_pct_points=spring_index[year],
            standardized_index=z_score,
        )
        for year, z_score in zip(years, z_scores)
    ]
    return EnvironmentResponse(
        observations=observations,
        favourable_pool=favourable,
        unfavourable_pool=unfavourable,
    )


@router.post("/simulations/baseline", response_model=BaselineSimulationResponse,
             tags=["simulations"])
def run_baseline_simulation(request: SimulationRequest):
    """Run the no-control model and return trajectories with confidence bounds."""
    populations = simulation_without_control(
        num_trials=request.num_trials,
        num_steps=request.num_steps,
        birth_prob=request.birth_prob,
        death_prob=request.death_prob,
        max_pop=request.max_pop,
        initial_pop=request.initial_pop,
    )
    return BaselineSimulationResponse(
        num_trials=request.num_trials,
        num_steps=request.num_steps,
        populations=populations if request.include_trajectories else None,
        population=_confidence_series(populations),
    )


@router.post("/simulations/managed", response_model=ManagedSimulationResponse,
             tags=["simulations"])
def run_managed_simulation(request: ManagedSimulationRequest):
    """Run a selective-capture scenario using the local spring dataset."""
    if request.control_step >= request.num_steps:
        raise HTTPException(
            status_code=422,
            detail="control_step must be smaller than num_steps.",
        )
    _, _, z_scores = _read_environment()
    unfavourable, favourable = tercile_pools(z_scores)
    if request.scenario == "favourable":
        selected_pool = favourable
    elif request.scenario == "unfavourable":
        selected_pool = unfavourable
    else:
        selected_pool = z_scores
    if not selected_pool:
        raise HTTPException(
            status_code=422,
            detail="Not enough complete years to construct the selected environmental pool.",
        )

    populations, shy_populations = simulation_with_control(
        num_trials=request.num_trials,
        env_pool=selected_pool,
        num_steps=request.num_steps,
        control_step=request.control_step,
        birth_prob=request.birth_prob,
        death_prob=request.death_prob,
        max_pop=request.max_pop,
        initial_pop=request.initial_pop,
        inherit_prob=request.inherit_prob,
        p_shy_base=request.p_shy_base,
        shy_cost=request.shy_cost,
        capture_prob_active=request.capture_prob_active,
        capture_prob_shy=request.capture_prob_shy,
        gamma=request.gamma,
        drawdown_factor=request.drawdown_factor,
    )
    extinction_count = sum(population[-1] == 0 for population in populations)
    extinction_probability, extinction_lower, extinction_upper = calc_prop_ci(
        extinction_count, len(populations)
    )
    return ManagedSimulationResponse(
        scenario=request.scenario,
        num_trials=request.num_trials,
        num_steps=request.num_steps,
        populations=populations if request.include_trajectories else None,
        shy_populations=shy_populations if request.include_trajectories else None,
        population=_confidence_series(populations),
        shy_population=_confidence_series(shy_populations),
        extinction_probability=extinction_probability,
        extinction_ci95_lower=extinction_lower,
        extinction_ci95_upper=extinction_upper,
    )

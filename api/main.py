"""FastAPI application entry point."""

from fastapi import FastAPI

from .routes import router


app = FastAPI(
    title="Azibo Pike Population API",
    description=(
        "Stochastic pike population simulations for the Azibo Reservoir, "
        "including hydrological forcing and selective capture scenarios."
    ),
    version="0.1.0",
)
app.include_router(router, prefix="/api/v1")

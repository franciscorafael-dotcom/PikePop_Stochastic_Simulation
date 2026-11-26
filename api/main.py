"""FastAPI application entry point."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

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

dashboard_directory = Path(__file__).resolve().parents[1] / "dashboard"
assets_directory = Path(__file__).resolve().parents[1] / "assets"
app.mount("/dashboard", StaticFiles(directory=dashboard_directory), name="dashboard-assets")
app.mount("/assets", StaticFiles(directory=assets_directory), name="project-assets")


@app.get("/", include_in_schema=False)
def dashboard_home():
    """Serve the browser-based simulation dashboard."""
    return FileResponse(dashboard_directory / "index.html")

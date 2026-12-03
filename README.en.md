# Northern Pike Population Dynamics in the Azibo Reservoir

[Português](README.md) · **English**

Stochastic simulation project of the northern pike (*Esox lucius*) population in the Azibo Reservoir (Portugal). The model compares uncontrolled dynamics with selective-capture scenarios, behavioural profiles and hydrological variation based on reservoir data. The repository also includes a FastAPI API and a local web dashboard (available in Portuguese and English).

**Group:** Francisco Veiga (al82066) · Marco Maceda (al66694)

## Status and documentation

Reusable code lives in `sim/`, the API in `api/`, the dashboard in `dashboard/`, the data in `data/` and the existing tests in `tests/`. The problem set describes the problems and the methodology; it is not the final report. This repository does not contain the final report PDF.

- [Problem set and model specification](docs/PROBLEM_SET.en.md)
- [References and parameter justification](docs/azibo_references_and_parameters.en.md)
- [Notes on the environmental data](docs/DATA.md)

## Requirements

- Python 3.10 or later (the project uses modern type annotations).
- `pip` available in the Python installation.
- Installing the dependencies requires Internet access.

## Install and run

Run the commands from the project root folder. Creating and activating the virtual environment depends on the terminal.

### Windows PowerShell

```powershell
py -m venv .venv
& .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn api.main:app --reload
```

If the execution policy prevents activating the environment, allow scripts for this session only and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
& .\.venv\Scripts\Activate.ps1
```

### Windows Command Prompt (CMD)

```bat
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn api.main:app --reload
```

### Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn api.main:app --reload
```

On Debian/Ubuntu, if `venv` is not installed, install the `python3-venv` package through the distribution's package manager and repeat the commands.

### macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn api.main:app --reload
```

With the server running, open [http://127.0.0.1:8000](http://127.0.0.1:8000) to use the dashboard; the **PT/EN** button at the top switches the language. The interactive API documentation is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). To stop the server, press `Ctrl+C` in the terminal. To leave the virtual environment, run `deactivate`.

## Environmental data

The dashboard and the environment endpoint use `data/azibo_volume_data_clean.csv`, prepared from the source file `data/azibo_volume_data.csv`. For each year with both records, the model computes the difference between the May and March percentage volume; incomplete years are excluded. Instructions and known gaps are in [docs/DATA.md](docs/DATA.md).

To rebuild the clean CSV, with the virtual environment active, run from the root:

```bash
python scripts/prepare_azibo_data.py
```

The command is the same in all four terminals once the virtual environment is active. The script requires the dependencies listed in `requirements.txt`.

## Tests

To run the existing suite, from the project root and with the virtual environment active:

```bash
python -m pytest
```

## Project structure

| Path | Contents |
|---|---|
| `sim/` | Model classes, simulations, statistics and environmental transformation |
| `api/` | FastAPI application, routes and validation schemas |
| `dashboard/` | Web interface served by the API itself (PT/EN) |
| `data/` | Original series and clean volume CSV |
| `scripts/` | Environmental data preparation |
| `tests/` | Unit and simulation tests |
| `plots/` | Plotting helper functions |
| `docs/` | Problem set, references and data notes (PT and EN) |

## Limits and results

`max_pop` is a model scale, not a census of pike. The project has no public abundance series for Azibo to directly validate the simulated population. The results are explorations of the model and depend on the assumptions described in the problem set. The reference values published in the statistical tests section of the problem set were computed with a synthetic environmental series; they must not be presented as results recomputed with the real series without running that analysis.

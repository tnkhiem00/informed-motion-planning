"""AS14 selection measured with Docker Desktop Linux on Windows/WSL2."""

STATUS = "selected"
SOURCE = "docs/specifications/plans/2026-12-01-AS14-tuning/decision.md"
MEASUREMENT_ENVIRONMENT = "Docker Desktop Linux on Windows/WSL2"

RRT_STAR_OPTIONS = {
    "eta": 2.0,
    "gamma_factor": 1.1,
    "goal_bias": 0.2,
    "rewire": True,
    "log_interval_ms": 20,
}

# OMPL's eta is its range, not the RRT* steering step. Keep the CLI default.
OMPL_OPTIONS = {"eta": 1.0}

# Apply the same time budget to both RRT* planners and OMPL RRT-Connect.
TIME_MS_BY_DIM = {2: 2000, 3: 5000, 4: 5000}

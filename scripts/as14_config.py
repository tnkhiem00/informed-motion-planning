"""AS14 search space; the handoff selection lives in as14_selected.py."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENES = (
    "c1_a_tune.scene",
    "c1_b_tune.scene",
    "c2_w06_tune.scene",
    "c3_2d_a_tune.scene",
    "c3_3d_a_tune.scene",
    "c3_4d_a_tune.scene",
)
PLANNERS = ("rrt_star", "informed_rrt_star")
PILOT_SEEDS = (0, 1, 2)
CONFIRM_SEEDS = tuple(range(10, 20))
ETA = (0.5, 1.0, 2.0)
GAMMA_FACTOR = (0.5, 1.1, 2.0, 4.0)
GOAL_BIAS = (0.0, 0.05, 0.2)
PILOT_TIME_MS = {2: 2000, 3: 5000, 4: 5000}
CONFIRM_TIME_MS = ({2: 2000, 3: 5000, 4: 5000},
                   {2: 4000, 3: 8000, 4: 8000})
LOG_INTERVAL_MS = 20

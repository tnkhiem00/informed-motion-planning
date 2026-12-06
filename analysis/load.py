"""Read the AS13 manifest, benchmark observations and AS07 references."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

KEY = ["experiment", "scene_id", "dim", "planner"]
IDENTITY = ["planner", "scene_id", "dim", "seed", "run_id"]
PATH_QUALITY = ["clearance", "smoothness"]
RESOURCES = ["peak_memory_kb", "collision_checks", "nodes_expanded"]
# Allow at most 50 microseconds of clock jitter at scheduled log boundaries.
MAX_LOG_JITTER_MS = .05


def observation_times(time, completion, budget, interval):
    nominal = np.where(completion, budget, np.floor(time / interval) * interval)
    tolerance = min(MAX_LOG_JITTER_MS, interval / 100)
    eligible = completion | (time <= budget)
    snap = eligible & (nominal > 0) & (nominal <= time) & (time <= nominal + tolerance)
    # A late periodic observation immediately before completion can have a
    # later timestamp than the snapped completion. Keep selection ordered.
    return np.maximum.accumulate(np.where(snap, nominal, time))


def manifest_path(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"manifest path escapes the raw directory: {name}")
    return path


def read_run(root, entry):
    path = manifest_path(root, entry["csv"])
    meta_path = manifest_path(root, entry["meta"])
    meta = dict(line.split("=", 1) for line in meta_path.read_text().splitlines())
    rows = pd.read_csv(path, dtype={"scene_id": str, "planner": str},
                       float_precision="round_trip")
    for key in IDENTITY:
        if str(entry[key]) != meta[key] or not rows[key].eq(entry[key]).all():
            raise ValueError(f"{path}: inconsistent {key}")

    time = rows.elapsed_ms.to_numpy()
    actual = rows.loc[rows.peak_memory_kb.notna()]
    if len(actual) != 1 or not rows.elapsed_ms.is_monotonic_increasing:
        raise ValueError(f"{path}: expected ordered rows and one completion")
    final = actual.iloc[0]
    budget = float(meta["max_time_ms"])
    interval = float(meta["log_interval_ms"])
    first = float(meta["first_solution_ms"] or "inf")
    if (not np.isfinite(interval) or interval <= 0 or not np.isfinite(budget) or budget <= 0
            or budget != entry["options"]["max_time_ms"]
            or interval != entry["options"]["log_interval_ms"]
            or final.elapsed_ms != float(meta["elapsed_ms"])
            or np.isnan(first) or first < 0 or (np.isfinite(first) and first > final.elapsed_ms)):
        raise ValueError(f"{path}: invalid time metadata")

    # Use a common per-scene time grid, including the budget. OMPL has one
    # fixed path, whose cost becomes available at the exact solution time.
    grid = np.linspace(0, budget, 101)
    solved = first <= grid
    if entry["planner"] == "ompl_rrtconnect":
        sampled_cost = np.where(solved, final.best_cost, np.inf)
        quality = final[PATH_QUALITY] if solved[-1] else dict.fromkeys(PATH_QUALITY, np.nan)
    else:
        observed = observation_times(time, rows.peak_memory_kb.notna(), budget, interval)
        index = np.searchsorted(observed, np.nextafter(grid, np.inf), side="right") - 1
        cost = rows.best_cost.to_numpy()[index]
        available = (index >= 0) & np.isfinite(cost)
        # A solution event may precede the first recorded finite cost. Leave
        # cost missing until an eligible observation contains the path.
        sampled_cost = np.where(solved, np.where(available, cost, np.nan), np.inf)
        quality = (rows.iloc[index[-1]][PATH_QUALITY] if solved[-1] and available[-1]
                   else dict.fromkeys(PATH_QUALITY, np.nan))

    info = {key: entry[key] for key in (*KEY, "seed", "run_id")}
    samples = pd.DataFrame(dict(info, time_ms=grid, cost=sampled_cost, solved=solved))
    summary = dict(info, budget_ms=budget, elapsed_ms=final.elapsed_ms,
                   cost=sampled_cost[-1], solved=bool(solved[-1]),
                   first_solution_ms=first if solved[-1] else np.inf,
                   iter=final["iter"], **{name: quality[name] for name in PATH_QUALITY},
                   **{name: final[name] for name in RESOURCES})

    # Use increments between actual RRT* observations. OMPL exposes no
    # iteration counter, and its replay rows contain no timing for iterations.
    timing = rows[["elapsed_ms", "iter", "nodes_expanded"]].dropna().copy()
    timing["ms_per_iteration"] = timing.elapsed_ms.diff() / timing["iter"].diff().replace(0, np.nan)
    timing = timing.loc[(timing.ms_per_iteration > 0) & (timing.nodes_expanded > 1)]
    return summary, samples, timing.assign(**info)


def load(raw, optimal):
    root = Path(raw).resolve()
    manifest = json.loads((root / "as13_manifest.json").read_text())
    if manifest["schema_version"] != 1 or not manifest["runs"]:
        raise ValueError("expected a nonempty AS13 schema v1 manifest")
    summaries, samples, timings = zip(*(read_run(root, entry) for entry in manifest["runs"]))
    runs = pd.DataFrame(summaries)
    if runs.duplicated(KEY + ["seed", "run_id"]).any():
        raise ValueError("duplicate run identity")
    if (runs.groupby("scene_id")[["dim", "budget_ms"]].nunique() > 1).any().any():
        raise ValueError("a scene must have one dimension and one comparison budget")

    reference = pd.read_csv(optimal, dtype={"scene_id": str})
    missing = set(runs.loc[runs.dim.eq(2), "scene_id"]) - set(reference.scene_id)
    if missing:
        raise ValueError(f"missing AS07 references: {', '.join(sorted(missing))}")
    points = pd.concat(samples, ignore_index=True)
    points = points.merge(reference[["scene_id", "c_star"]], on="scene_id",
                          how="left", validate="many_to_one")
    valid = points.dim.eq(2) & np.isfinite(points.c_star) & points.c_star.gt(0)
    points["gap"] = np.nan
    points.loc[valid, "gap"] = (points.loc[valid, "cost"] - points.loc[valid, "c_star"]) / points.loc[valid, "c_star"]
    return runs, points, pd.concat(timings, ignore_index=True)

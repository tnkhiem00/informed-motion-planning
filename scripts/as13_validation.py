"""Check a benchmark CSV and its metadata against the AS13 manifest"""
import csv
import math

from experiments import OMPL

HEADER = ("planner scene_id dim seed run_id iter elapsed_ms best_cost clearance smoothness "
          "collision_checks nodes_expanded peak_memory_kb").split()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def count(value):
    require(value.isascii() and value.isdecimal(), f"invalid count {value!r}")
    return int(value)


def measurement(value):
    number = float(value)
    require(math.isfinite(number) and number >= 0, f"invalid measurement {value!r}")
    return number


def metadata(path, run):
    entries = {}
    for line in path.read_text().splitlines():
        key, sep, value = line.partition("=")
        require(sep and key and key not in entries, f"malformed metadata {line!r}")
        entries[key] = value
    expected = {key: run[key] for key in (*HEADER[:5], "scene_file")}
    expected.update(run["options"], max_iterations="", max_collision_checks="")
    ompl = run["planner"] == OMPL
    if ompl:
        expected["ompl_seed"] = run["seed"] or 1000003
        require(not {"gamma_factor", "goal_bias", "rewire"}.intersection(entries), "RRT* options on OMPL")
    else:
        require("ompl_seed" not in entries, "OMPL seed on RRT*")
    for key, value in expected.items():
        actual = entries[key]
        if key in run["options"] and key != "rewire":
            matches = measurement(actual) == value
        else:
            matches = actual == (str(value).lower() if isinstance(value, bool) else str(value))
        require(matches, f"{key}: expected {value}, got {actual!r}")
    elapsed = measurement(entries["elapsed_ms"])
    first = entries["first_solution_ms"]
    first = measurement(first) if first != "" else None
    require(first is None or first <= elapsed, "first solution after completion")
    reason = "planner_finished" if ompl and first is not None else "time_limit"
    require(entries["stop_reason"] == reason, "unexpected stop_reason")
    if reason == "time_limit":
        require(elapsed >= run["options"]["max_time_ms"], "early time_limit")
    return elapsed, first


def validate(csv_path, meta_path, run):
    elapsed, first = metadata(meta_path, run)
    ompl = run["planner"] == OMPL
    budget = run["options"]["max_time_ms"]
    interval = run["options"]["log_interval_ms"]
    identity = [str(run[key]) for key in HEADER[:5]]
    completions = 0
    times = []
    previous_cost = math.inf
    fixed_quality = None
    with csv_path.open(newline="") as stream:
        rows = csv.reader(stream, strict=True)
        require(next(rows, []) == HEADER, "incorrect CSV header")
        for row in rows:
            require(len(row) == len(HEADER) and row[:5] == identity, "incorrect row identity/width")
            it, ms, cost, clearance, smoothness, checks, nodes, peak = row[5:]
            t = measurement(ms)
            require(not times or t >= times[-1], "unordered observations")
            times.append(t)
            actual = bool(peak)
            if actual:
                require(count(peak) > 0 and t == elapsed, "invalid completion peak/time")
                completions += 1
            if ompl:
                require(it == "", "OMPL iteration must be blank")
            else:
                count(it)
                require(t <= elapsed and not (completions and not actual), "row after completion")
            if actual or not ompl:
                count(checks)
                count(nodes)
            else:
                require(checks == nodes == "", "resources on synthetic replay")
            solved = cost != "inf"
            if ompl or actual:
                require(solved == (first is not None and t >= first), "solution/timestamp mismatch")
            if solved:
                require(first is not None and t >= first, "finite cost before first solution")
                quality = tuple(map(measurement, (cost, clearance, smoothness)))
                require(quality[0] <= previous_cost or math.isclose(quality[0], previous_cost, rel_tol=1e-12),
                        "best cost increased")
                previous_cost = quality[0]
                if ompl:
                    require(fixed_quality in (None, quality), "OMPL path metrics changed")
                    fixed_quality = quality
            else:
                require(first is None or t <= first, "unsolved observation after first solution")
                require(clearance == smoothness == "" and previous_cost == math.inf, "invalid unsolved row")
    require(completions == 1, "expected exactly one actual completion")
    if ompl:
        ticks = set(range(interval, budget, interval)) | {budget, elapsed}
        require(times == sorted(ticks), "incomplete or duplicated OMPL grid")
    if first is None:
        return "no-solution"
    return "late-solution" if first > budget else "solved"


def inspect(root, run):
    paths = [root / run[key] for key in ("csv", "meta")]
    try:
        for path in paths:
            require(path.resolve() == path, f"symlink in expected path {path}")
        if all(not path.exists() for path in paths):
            return "missing"
        require(all(path.is_file() for path in paths), "incomplete CSV/meta pair")
        return validate(*paths, run)
    except (ValueError, KeyError, OSError, RuntimeError, csv.Error) as error:
        raise ValueError(f"{paths[0]}: {error}") from error

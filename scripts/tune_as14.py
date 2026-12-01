#!/usr/bin/env python3
"""Run and summarize the AS14 tune set. Never accept evaluation scenes."""

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import shlex
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

import as14_config as cfg

RUN_LABEL = os.environ.get("AS14_RUN_LABEL", "")
if RUN_LABEL and (not RUN_LABEL.replace("_", "").replace("-", "").isalnum()):
    raise ValueError("AS14_RUN_LABEL must contain only letters, digits, _ or -")
RAW = cfg.ROOT / "results" / "raw" / "as14"
if RUN_LABEL:
    RAW /= RUN_LABEL
TABLES = cfg.ROOT / "results" / "tables"
CONTEXT = RAW / "run_context.json"
DIM = {name: (3 if "3d" in name else 4 if "4d" in name else 2)
       for name in cfg.SCENES}
RUN_FIELDS = ("stage", "eta", "gamma_factor", "goal_bias", "time_ms",
              "planner", "scene_id", "dim", "seed", "run_id", "success",
              "best_cost", "first_solution_ms", "elapsed_ms", "stop_reason",
              "csv_file", "replay_command")


def number(value):
    return format(value, ".12g")


def scene_path(name):
    if name not in cfg.SCENES:
        raise ValueError(f"Scene outside frozen AS14 tune manifest: {name}")
    path = (cfg.ROOT / "scenes" / "tune" / name).resolve(strict=True)
    if path.parent != (cfg.ROOT / "scenes" / "tune").resolve():
        raise ValueError(f"Scene escapes scenes/tune: {name}")
    return path


def read_meta(path):
    entries = {}
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            key, sep, value = line.rstrip("\n").partition("=")
            if not sep or not key or key in entries:
                raise ValueError(f"Invalid metadata line in {path}")
            entries[key] = value
    return entries


def current_context(binary):
    digest = hashlib.sha256()
    with binary.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    cpu = ""
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text(encoding="utf-8").splitlines():
            if line.startswith("model name"):
                cpu = line.partition(":")[2].strip()
                break
    commit = subprocess.check_output(["git", "-c", f"safe.directory={cfg.ROOT}",
                                      "rev-parse", "HEAD"],
                                     cwd=cfg.ROOT, text=True).strip()
    inputs = hashlib.sha256()
    for source in (cfg.ROOT / "scripts" / "as14_config.py",
                   cfg.ROOT / "scripts" / "tune_as14.py",
                   *(scene_path(name) for name in cfg.SCENES)):
        inputs.update(source.relative_to(cfg.ROOT).as_posix().encode("utf-8"))
        inputs.update(source.read_bytes())
    try:
        binary_command = "./" + binary.relative_to(cfg.ROOT).as_posix()
    except ValueError:
        binary_command = str(binary)
    return {"commit": commit, "binary": binary_command,
            "binary_sha256": digest.hexdigest(),
            "host": platform.platform(), "cpu": cpu,
            "inputs_sha256": inputs.hexdigest()}


def ensure_context(binary):
    actual = current_context(binary)
    if CONTEXT.exists():
        stored = json.loads(CONTEXT.read_text(encoding="utf-8"))
        # A docs-only commit changes HEAD without changing a measured run.
        measured = ("binary", "binary_sha256", "host", "cpu", "inputs_sha256")
        if any(stored.get(key) != actual.get(key) for key in measured):
            raise ValueError(f"AS14 run context differs from {CONTEXT}; use a separate raw directory")
        return
    if any(RAW.rglob("*.csv")):
        raise ValueError(f"Raw runs exist without {CONTEXT}; inspect their provenance")
    RAW.mkdir(parents=True, exist_ok=True)
    with CONTEXT.open("x", encoding="utf-8") as stream:
        json.dump(actual, stream, indent=2, sort_keys=True)
        stream.write("\n")


def final_row(path):
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    final = [row for row in rows if row.get("peak_memory_kb")]
    if len(final) != 1:
        raise ValueError(f"Expected one measured final row in {path}")
    return final[0]


def output_path(stage, eta, gamma, bias, time_ms, planner, scene, seed):
    tag = (f"eta{number(eta)}_gamma{number(gamma)}_bias{number(bias)}"
           f"_time{time_ms}")
    return RAW / stage / tag / planner / f"{Path(scene).stem}_seed{seed}.csv"


def read_run(path, expected=None):
    meta = read_meta(path.with_suffix(".meta"))
    row = final_row(path)
    for key in ("planner", "scene_id", "dim", "seed", "run_id"):
        if meta[key] != row[key]:
            raise ValueError(f"CSV/meta {key} mismatch in {path}")
    if expected:
        for key, value in expected.items():
            actual = meta.get(key)
            matches = (math.isclose(float(actual), float(value), rel_tol=1e-12)
                       if key in ("eta", "gamma_factor", "goal_bias", "max_time_ms",
                                  "log_interval_ms", "clearance_step") and actual is not None
                       else actual == str(value))
            if not matches:
                raise ValueError(f"Expected {key}={value} in {path}, got {meta.get(key)}")
    cost = float(row["best_cost"])
    if math.isnan(cost) or cost < 0:
        raise ValueError(f"Invalid best_cost in {path}")
    return meta, row, cost


def candidate_runs(args):
    if args.stage == "eta":
        triples = ((eta, 1.1, 0.05) for eta in cfg.ETA)
    elif args.stage == "gamma":
        triples = ((args.eta, gamma, 0.05) for gamma in cfg.GAMMA_FACTOR)
    elif args.stage == "bias":
        triples = ((args.eta, args.gamma_factor, bias) for bias in cfg.GOAL_BIAS)
    else:
        triples = ((args.eta, args.gamma_factor, args.goal_bias),)
    for eta, gamma, bias in triples:
        for scene in cfg.SCENES:
            dim = DIM[scene]
            budgets = (cfg.CONFIRM_TIME_MS[0][dim], cfg.CONFIRM_TIME_MS[1][dim]) \
                if args.stage == "confirm" else (cfg.PILOT_TIME_MS[dim],)
            seeds = cfg.CONFIRM_SEEDS if args.stage == "confirm" else cfg.PILOT_SEEDS
            for time_ms in budgets:
                for planner in cfg.PLANNERS:
                    for seed in seeds:
                        yield eta, gamma, bias, time_ms, planner, scene, seed


def run(args):
    binary = Path(args.binary).resolve(strict=True)
    if args.stage in ("gamma", "bias", "confirm") and args.eta is None:
        raise ValueError("--eta required for this stage")
    if args.stage in ("bias", "confirm") and args.gamma_factor is None:
        raise ValueError("--gamma-factor required for this stage")
    if args.stage == "confirm" and args.goal_bias is None:
        raise ValueError("--goal-bias required for confirmation")
    if not args.dry_run:
        ensure_context(binary)
    print(f"host={platform.platform()} binary={binary}", flush=True)
    completed = skipped = reused = 0
    for eta, gamma, bias, time_ms, planner, scene, seed in candidate_runs(args):
        source = scene_path(scene)
        output = output_path(args.stage, eta, gamma, bias, time_ms,
                             planner, scene, seed)
        expected = {"planner": planner, "scene_id": source.stem, "dim": DIM[scene],
                    "seed": seed, "run_id": seed, "eta": number(eta),
                    "gamma_factor": number(gamma), "goal_bias": number(bias),
                    "max_time_ms": time_ms, "rewire": "true",
                    "log_interval_ms": cfg.LOG_INTERVAL_MS,
                    "clearance_step": number(eta / 10),
                    "max_iterations": "", "max_collision_checks": ""}
        if output.exists() and output.with_suffix(".meta").exists():
            try:
                read_run(output, expected)
                skipped += 1
                continue
            except (KeyError, ValueError, OSError):
                pass
        command = [str(binary), "--planner", planner, "--scene", str(source),
                   "--seed", str(seed), "--run-id", str(seed),
                   "--time-ms", str(time_ms), "--eta", number(eta),
                   "--gamma-factor", number(gamma), "--goal-bias", number(bias),
                   "--log-interval-ms", str(cfg.LOG_INTERVAL_MS),
                   "--out", str(output)]
        if args.dry_run:
            print(shlex.join(command))
            continue
        output.parent.mkdir(parents=True, exist_ok=True)
        output.unlink(missing_ok=True)
        output.with_suffix(".meta").unlink(missing_ok=True)
        for previous in ("eta", "gamma", "bias"):
            if previous == args.stage:
                break
            prior = output_path(previous, eta, gamma, bias, time_ms,
                                planner, scene, seed)
            if prior.exists() and prior.with_suffix(".meta").exists():
                try:
                    read_run(prior, expected)
                except (KeyError, ValueError, OSError):
                    continue
                shutil.copy2(prior, output)
                shutil.copy2(prior.with_suffix(".meta"), output.with_suffix(".meta"))
                reused += 1
                break
        if output.exists():
            continue
        subprocess.run(command, cwd=cfg.ROOT, check=True)
        read_run(output, expected)
        completed += 1
        if completed % 12 == 0:
            print(f"completed={completed} resumed={skipped}", flush=True)
    print(f"completed={completed} resumed={skipped} reused={reused}")


def summarize(args):
    if not RAW.exists() or not any(RAW.rglob("*.csv")):
        raise ValueError("No AS14 raw data yet")
    if not CONTEXT.exists():
        raise ValueError(f"Missing AS14 run context: {CONTEXT}")
    context = json.loads(CONTEXT.read_text(encoding="utf-8"))
    if args.binary:
        binary = Path(args.binary).resolve(strict=True)
        digest = hashlib.sha256(binary.read_bytes()).hexdigest()
        if digest != context["binary_sha256"]:
            raise ValueError(f"Binary differs from AS14 run context: {binary}")
    def in_grid(value, candidates):
        return any(math.isclose(value, candidate, rel_tol=1e-12, abs_tol=1e-12)
                   for candidate in candidates)

    records = []
    for path in sorted(RAW.glob("*/*/*/*.csv")):
        stage = path.relative_to(RAW).parts[0]
        if stage not in ("eta", "gamma", "bias", "confirm"):
            continue
        meta = read_meta(path.with_suffix(".meta"))
        scene = meta["scene_id"] + ".scene"
        source = scene_path(scene)
        if meta["planner"] not in cfg.PLANNERS:
            raise ValueError(f"Unexpected planner in {path}")
        eta = float(meta["eta"])
        gamma = float(meta["gamma_factor"])
        bias = float(meta["goal_bias"])
        time_ms = int(meta["max_time_ms"])
        seed = int(meta["seed"])
        dim = DIM[scene]
        if (not in_grid(eta, cfg.ETA) or
                not in_grid(gamma, cfg.GAMMA_FACTOR) or
                not in_grid(bias, cfg.GOAL_BIAS) or
                (stage == "eta" and (not in_grid(gamma, (1.1,)) or
                                     not in_grid(bias, (0.05,)))) or
                (stage == "gamma" and not in_grid(bias, (0.05,)))):
            raise ValueError(f"Unexpected AS14 parameter grid in {path}")
        budgets = (cfg.CONFIRM_TIME_MS[0][dim], cfg.CONFIRM_TIME_MS[1][dim]) \
            if stage == "confirm" else (cfg.PILOT_TIME_MS[dim],)
        seeds = cfg.CONFIRM_SEEDS if stage == "confirm" else cfg.PILOT_SEEDS
        if time_ms not in budgets or seed not in seeds:
            raise ValueError(f"Unexpected AS14 time budget or seed in {path}")
        if path != output_path(stage, eta, gamma, bias, time_ms,
                               meta["planner"], scene, seed):
            raise ValueError(f"AS14 output path does not match metadata: {path}")
        expected = {"planner": meta["planner"], "scene_id": source.stem,
                    "dim": dim, "seed": seed, "run_id": seed,
                    "eta": number(eta), "gamma_factor": number(gamma),
                    "goal_bias": number(bias), "max_time_ms": time_ms,
                    "rewire": "true", "log_interval_ms": cfg.LOG_INTERVAL_MS,
                    "clearance_step": number(eta / 10),
                    "max_iterations": "", "max_collision_checks": ""}
        meta, row, cost = read_run(path, expected)
        success = math.isfinite(cost)
        relative_output = path.relative_to(cfg.ROOT).as_posix()
        command = [context["binary"], "--planner", meta["planner"],
                   "--scene", f"scenes/tune/{scene}", "--seed", meta["seed"],
                   "--run-id", meta["run_id"], "--time-ms", meta["max_time_ms"],
                   "--eta", number(float(meta["eta"])),
                   "--gamma-factor", number(float(meta["gamma_factor"])),
                   "--goal-bias", number(float(meta["goal_bias"])),
                   "--log-interval-ms", meta["log_interval_ms"],
                   "--out", relative_output]
        records.append(dict(stage=stage, eta=number(eta),
                            gamma_factor=number(gamma),
                            goal_bias=number(bias),
                            time_ms=meta["max_time_ms"], planner=meta["planner"],
                            scene_id=meta["scene_id"], dim=meta["dim"],
                            seed=meta["seed"], run_id=meta["run_id"],
                            success=int(success), best_cost=row["best_cost"],
                            first_solution_ms=meta["first_solution_ms"],
                            elapsed_ms=meta["elapsed_ms"],
                            stop_reason=meta["stop_reason"],
                            csv_file=relative_output,
                            replay_command=shlex.join(command)))
    if not records:
        raise ValueError("No completed AS14 runs")
    TABLES.mkdir(parents=True, exist_ok=True)
    prefix = f"as14_{RUN_LABEL}_" if RUN_LABEL else "as14_"
    target = TABLES / f"{prefix}tuning.csv"
    with target.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=RUN_FIELDS)
        writer.writeheader()
        writer.writerows(records)
    groups = {}
    for record in records:
        scene = record["scene_id"]
        cls = scene.split("_")[0].upper()
        key = tuple(record[name] for name in ("stage", "eta", "gamma_factor",
                    "goal_bias", "time_ms", "planner")) + (cls, record["dim"])
        groups.setdefault(key, []).append(record)
    summary = TABLES / f"{prefix}summary.csv"
    fields = ("stage", "eta", "gamma_factor", "goal_bias", "time_ms",
              "planner", "class", "dim", "successes", "runs",
              "success_rate", "median_success_cost", "median_first_solution_ms")
    with summary.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields)
        for key, items in sorted(groups.items()):
            costs = [float(x["best_cost"]) for x in items if int(x["success"])]
            first = [float(x["first_solution_ms"]) for x in items
                     if x["first_solution_ms"]]
            writer.writerow((*key, len(costs), len(items), number(len(costs) / len(items)),
                             number(statistics.median(costs)) if costs else "inf",
                             number(statistics.median(first)) if first else ""))
    scene_groups = {}
    for record in records:
        key = tuple(record[name] for name in ("stage", "eta", "gamma_factor",
                    "goal_bias", "time_ms", "planner", "scene_id"))
        scene_groups.setdefault(key, []).append(record)
    scene_summary = TABLES / f"{prefix}scene_summary.csv"
    with scene_summary.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(("stage", "eta", "gamma_factor", "goal_bias", "time_ms",
                         "planner", "scene_id", "successes", "runs", "success_rate",
                         "median_success_cost", "median_first_solution_ms"))
        for key, items in sorted(scene_groups.items()):
            costs = [float(x["best_cost"]) for x in items if int(x["success"])]
            first = [float(x["first_solution_ms"]) for x in items
                     if x["first_solution_ms"]]
            writer.writerow((*key, len(costs), len(items), number(len(costs) / len(items)),
                             number(statistics.median(costs)) if costs else "inf",
                             number(statistics.median(first)) if first else ""))
    print(f"{len(records)} runs -> {target.relative_to(cfg.ROOT)}, "
          f"{summary.relative_to(cfg.ROOT)}, {scene_summary.relative_to(cfg.ROOT)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    runner = sub.add_parser("run", help="Run/resume one search stage")
    runner.add_argument("--stage", choices=("eta", "gamma", "bias", "confirm"), required=True)
    runner.add_argument("--binary", default=str(cfg.ROOT / "build-docker" / "imp_bench"))
    runner.add_argument("--eta", type=float)
    runner.add_argument("--gamma-factor", type=float)
    runner.add_argument("--goal-bias", type=float)
    runner.add_argument("--dry-run", action="store_true")
    summary = sub.add_parser("summarize", help="Regenerate tables from raw CSV/meta")
    summary.add_argument("--binary", help="Optionally verify the original measured binary")
    args = parser.parse_args()
    try:
        run(args) if args.command == "run" else summarize(args)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"AS14: {error}\n")


if __name__ == "__main__":
    main()

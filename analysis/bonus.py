"""Summarize the complete AS16 Panda matrix and paired profiler measurements."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

from stats import metric, success_interval

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bonus"))
from run_experiments import PLANNERS, TIMEOUTS, PROFILE, HEADER, matrix, one_row, validate


LABELS = dict(zip(PLANNERS, ("FCIT*", "AORRTC", "RRT-Connect")))
GROUP = ["environment", "planner"]


def load_runs(root):
    manifest = json.loads((root / "manifest.json").read_text())
    runs = list(matrix(False))
    inventory = pd.read_csv(root / "inventory.csv").set_index(["problem", "planner", "seed"])
    expected = {(problem.stem, planner, seed) for problem, planner, seed, _ in runs}
    if not inventory.index.is_unique or set(inventory.index) != expected:
        raise ValueError("Expected the complete AS16 inventory with unique run IDs")
    if (manifest["runs"] != len(runs) or manifest["profile_enabled"] is not True
            or manifest["problems"] != {
                p.stem: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in {problem for problem, *_ in runs}
            }):
        raise ValueError("AS16 manifest does not match the profiled Panda matrix")
    records = []
    for problem, planner, seed, timeout in runs:
        key = (problem.stem, planner, seed)
        entry = inventory.loc[key]
        directory = root / problem.stem / planner / str(seed)
        status = entry["status"]
        if entry["timeout_s"] != timeout or status != (directory / "status").read_text().strip():
            raise ValueError(f"Inventory mismatch for {key}")
        record = dict(environment=problem.stem.rsplit("_", 1)[0], problem=problem.stem,
                      planner=planner, seed=seed, status=status, cost=math.inf, time_ms=math.inf,
                      cc_fraction=math.nan, cc_ms=math.nan, total_ms=math.nan, cc_calls=math.nan)
        if status != "timeout":
            if validate(directory, problem, planner, seed) != status:
                raise ValueError(f"Invalid run artifacts for {key}")
            row = one_row(directory / "run.csv", HEADER)
            profile = one_row(directory / "run.csv.profile.csv", PROFILE)
            record.update({field: float(profile[field]) for field in
                           ("cc_fraction", "cc_ms", "total_ms", "cc_calls")})
            if status == "solved":
                record.update(cost=float(row["best_cost"]), time_ms=float(row["elapsed_ms"]))
        elif set(p.name for p in directory.iterdir()) != {"status"}:
            raise ValueError(f"Unexpected timing artifacts for timeout {key}")
        records.append(record)
    return pd.DataFrame(records), manifest


def load_overhead(root, manifest):
    if (root / "revision.txt").read_text().strip() != manifest["revision"]:
        raise ValueError("Overhead revision differs from benchmark revision")
    hashes = (root / "binaries.sha256").read_text().splitlines()
    if len(hashes) != 2 or hashes[1].split(maxsplit=1)[0] != manifest["binary_sha256"]:
        raise ValueError("Overhead ON binary differs from benchmark binary")
    records = []
    for env in TIMEOUTS:
        for planner in PLANNERS:
            file = root / f"{env}_{planner}.csv"
            pairs = pd.read_csv(file, dtype={"off_solved": str, "on_solved": str})
            if (len(pairs) != 10 or set(pairs.seed) != set(range(10))
                    or not pairs.planner.eq(planner).all()
                    or not pairs[["off_solved", "on_solved"]].isin(
                        ["False", "True", "timeout"]).all().all()):
                raise ValueError(f"Invalid overhead pairs in {file}")
            matched = pairs.off_solved.eq(pairs.on_solved)
            timed_out = pairs.off_solved.eq("timeout") | pairs.on_solved.eq("timeout")
            if not (matched & ~timed_out).any():
                raise ValueError(f"No valid ON/OFF pairs in {file}")
            for code, status in (("True", "solved"), ("False", "unsolved")):
                group = pairs.loc[matched & pairs.off_solved.eq(code)]
                if group.empty:
                    continue
                times = group[["off_ms", "on_ms"]].to_numpy()
                if not (np.isfinite(times).all() and (times > 0).all()):
                    raise ValueError(f"Invalid overhead timings in {file}")
                off, on = np.median(times, axis=0)
                records.append(dict(environment=env, planner=planner, status=status,
                                    pairs=len(group), excluded_timeout=int(timed_out.sum()),
                                    excluded_mismatch=int((~timed_out & ~matched).sum()),
                                    off_median_ms=off, on_median_ms=on,
                                    overhead_pct=100 * (on / off - 1)))
    return pd.DataFrame(records)


def summarize(runs):
    summaries, comparisons = [], []
    for (env, planner), group in runs.groupby(GROUP, sort=False):
        n = len(group)
        solved = int(group.status.eq("solved").sum())
        rate, low, high = success_interval(solved, n)
        summaries.append(dict(environment=env, planner=planner, runs=n, solved=solved,
                              timeouts=int(group.status.eq("timeout").sum()),
                              success_rate=rate, success_ci_low=low, success_ci_high=high,
                              **metric(group.time_ms, "time_ms"), **metric(group.cost, "cost"),
                              **metric(group.cc_fraction, "cc_fraction"),
                              **metric(group.cc_fraction_corrected, "cc_fraction_corrected")))
    for (env, problem), group in runs.groupby(["environment", "problem"], sort=False):
        fcit = group.loc[group.planner.eq("vamp_fcit")]
        for planner in PLANNERS[1:]:
            other = group.loc[group.planner.eq(planner)]
            for field in ("time_ms", "cost"):
                u, p = mannwhitneyu(fcit[field], other[field], alternative="two-sided")
                comparisons.append(dict(environment=env, problem=problem, baseline=planner,
                                        metric=field, n_fcit=len(fcit), n_baseline=len(other),
                                        u=u, p_value=p))
    tests = pd.DataFrame(comparisons)
    ordered = tests.p_value.sort_values()
    tests["p_holm"] = np.minimum(1, ((len(ordered) - np.arange(len(ordered))) * ordered).cummax())
    return pd.DataFrame(summaries), tests


def correct_fractions(runs, overhead, clock_ns):
    needs_correction = overhead.loc[overhead.overhead_pct.gt(10), GROUP + ["status"]]
    required = set(needs_correction.itertuples(index=False, name=None))
    completed = runs.cc_fraction.notna()
    runs["cc_fraction_corrected"] = np.nan
    groups = runs.loc[completed].groupby(GROUP + ["status"])
    missing_clock = {key[:2] for key in required.intersection(groups.groups)} if clock_ns is None else set()
    for key, group in groups:
        if key[:2] in missing_clock:
            continue
        if key not in required:
            runs.loc[group.index, "cc_fraction_corrected"] = group.cc_fraction
            continue
        clock_ms = group.cc_calls * clock_ns / 1e6
        total = group.total_ms - 2 * clock_ms
        invalid = total.le(0)
        if invalid.any():
            raise ValueError(f"{key}: nonpositive total after clock correction in {invalid.sum()} run(s)")
        fraction = ((group.cc_ms - clock_ms).clip(lower=0) / total).clip(upper=1)
        runs.loc[group.index, "cc_fraction_corrected"] = fraction
    return required


def success_curve(times_ms, deadline):
    times, counts = np.unique(times_ms[np.isfinite(times_ms)], return_counts=True)
    fractions = counts.cumsum() / len(times_ms)
    final = fractions[-1] if len(fractions) else 0.0
    return np.r_[0, times, deadline], np.r_[0, fractions, final]


def figures(runs, summary, out, corrected):
    fraction = "cc_fraction_corrected" if corrected else "cc_fraction"
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), sharey=True)
    for env, ax in zip(TIMEOUTS, axes):
        group = summary.loc[summary.environment.eq(env)].set_index("planner").loc[list(PLANNERS)]
        median = group[f"{fraction}_median"].to_numpy() * 100
        low, high = (group[f"{fraction}_{q}"].to_numpy() * 100 for q in ("q25", "q75"))
        ax.bar(list(LABELS.values()), median, yerr=[median - low, high - median], capsize=4)
        ax.set_title(env.replace("_", " "))
        ax.tick_params(axis="x", labelrotation=20)
    axes[0].set_ylabel("Collision checking (% of full solve)")
    axes[0].set_ylim(0, 100)
    fig.suptitle(("Calibrated where required" if corrected else "Raw profiler measurements")
                 + " · median and IQR")
    fig.tight_layout()
    fig.savefig(out / "panda_collision.pdf", metadata={"CreationDate": None})
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4), sharey=True)
    cdf = []
    for env, ax in zip(TIMEOUTS, axes):
        for planner, label in LABELS.items():
            group = runs.loc[runs.environment.eq(env) & runs.planner.eq(planner)]
            times, fractions = success_curve(group.time_ms.to_numpy(), TIMEOUTS[env] * 1000)
            cdf.extend((env, planner, t, f) for t, f in zip(times[1:-1], fractions[1:-1]))
            ax.step(times, fractions, where="post", label=label)
        ax.set_xscale("symlog", linthresh=0.01)
        ax.set(xlabel="First solution (ms)", title=env.replace("_", " "), ylim=(0, 1.04))
    axes[0].set_ylabel("Fraction of all runs solved")
    axes[-1].legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(out / "panda_success_cdf.pdf", metadata={"CreationDate": None})
    plt.close(fig)
    pd.DataFrame(cdf, columns=GROUP + ["time_ms", "fraction_solved"]).to_csv(
        out / "panda_success_cdf.csv", index=False, float_format="%.9g")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", required=True, type=Path)
    parser.add_argument("--overhead", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--clock-ns", type=float, help="Median steady_clock call cost on benchmark host")
    args = parser.parse_args()
    if args.clock_ns is not None and not (math.isfinite(args.clock_ns) and args.clock_ns > 0):
        parser.error("--clock-ns must be finite and positive")
    runs, manifest = load_runs(args.runs)
    overhead = load_overhead(args.overhead, manifest)
    required = correct_fractions(runs, overhead, args.clock_ns)
    summary, comparisons = summarize(runs)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, frame in (("summary", summary), ("mann_whitney", comparisons), ("overhead", overhead)):
        frame.to_csv(args.out / f"panda_{name}.csv", index=False, float_format="%.9g")
    figures(runs, summary, args.out, args.clock_ns is not None and bool(required))
    print(f"{len(runs)} runs, {len(comparisons)} comparisons, {len(required)} groups above 10% overhead")


if __name__ == "__main__":
    main()

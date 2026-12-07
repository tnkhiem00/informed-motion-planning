"""Paired profiler overhead pilot for the AS19 Panda smoke problem."""

import argparse
import csv
import io
import math
import statistics
import subprocess
import sys


def run(binary, planner, seed, iterations):
    result = subprocess.run(
        [binary, "--planner", planner, "--seed", str(seed),
         "--max-iterations", str(iterations)],
        capture_output=True, text=True, timeout=30, check=False,
    )
    if result.returncode not in (0, 4):
        raise RuntimeError(f"{binary} failed ({result.returncode}): {result.stderr}")
    rows = list(csv.DictReader(io.StringIO(result.stdout)))
    if len(rows) != 1:
        raise RuntimeError(f"Expected one CSV row from {binary}: {result.stdout}")
    row = rows[0]
    solved = row["best_cost"] != "inf"
    if solved != (result.returncode == 0):
        raise RuntimeError(f"Inconsistent solve status from {binary}: exit={result.returncode}, "
                           f"best_cost={row['best_cost']}")
    elapsed = float(row["total_ms"])
    if not math.isfinite(elapsed) or elapsed <= 0:
        raise RuntimeError(f"Invalid total_ms from {binary}: {row['total_ms']}")
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--off", required=True, help="Path to VAMP_CC_PROFILE=OFF binary")
    parser.add_argument("--on", required=True, help="Path to VAMP_CC_PROFILE=ON binary")
    parser.add_argument("--planner", required=True,
                        choices=("vamp_rrtc", "vamp_fcit", "vamp_aorrtc"))
    parser.add_argument("--seeds", type=int, default=10)
    parser.add_argument("--max-iterations", type=int, default=10000)
    args = parser.parse_args()
    if args.seeds < 2 or args.max_iterations < 1:
        parser.error("--seeds must be >= 2 and --max-iterations must be positive")

    writer = csv.writer(sys.stdout)
    writer.writerow(("planner", "seed", "off_ms", "on_ms", "overhead_pct", "off_solved", "on_solved"))
    matched = {True: ([], []), False: ([], [])}
    mismatched = 0
    for seed in range(args.seeds):
        # Alternate order to reduce systematic warm-up effects.
        order = (("off", args.off), ("on", args.on)) if seed % 2 == 0 else (
            ("on", args.on), ("off", args.off))
        measurements = {name: run(binary, args.planner, seed, args.max_iterations)
                        for name, binary in order}
        off, on = measurements["off"], measurements["on"]
        off_ms, on_ms = float(off["total_ms"]), float(on["total_ms"])
        off_solved, on_solved = off["best_cost"] != "inf", on["best_cost"] != "inf"
        if off_solved == on_solved:
            matched[off_solved][0].append(off_ms)
            matched[off_solved][1].append(on_ms)
            percentage = 100 * (on_ms / off_ms - 1)
        else:
            mismatched += 1
            percentage = ""
        writer.writerow((args.planner, seed, off_ms, on_ms, percentage,
                         off_solved, on_solved))
    for solved, label in ((True, "solved"), (False, "unsolved")):
        off_times, on_times = matched[solved]
        if off_times:
            median_off, median_on = statistics.median(off_times), statistics.median(on_times)
            print(f"status={label} pairs={len(off_times)} median_off_ms={median_off:.6f} "
                  f"median_on_ms={median_on:.6f} "
                  f"median_overhead_pct={100 * (median_on / median_off - 1):.3f}",
                  file=sys.stderr)
            if len(off_times) < 2:
                print(f"status={label} warning=single_pair_not_representative", file=sys.stderr)
    print(f"mismatched_pairs={mismatched} (excluded)", file=sys.stderr)
    if not any(off_times for off_times, _ in matched.values()):
        raise RuntimeError("No ON/OFF pairs with matching solve status")


if __name__ == "__main__":
    main()

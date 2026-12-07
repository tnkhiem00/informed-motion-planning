"""Paired profiler overhead pilot for the AS19 Panda smoke problem."""

import argparse
import csv
import io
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
    return rows[0]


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
    percentages = []
    off_times, on_times = [], []
    for seed in range(args.seeds):
        # Alternate order to reduce systematic warm-up effects.
        order = (("off", args.off), ("on", args.on)) if seed % 2 == 0 else (
            ("on", args.on), ("off", args.off))
        measurements = {name: run(binary, args.planner, seed, args.max_iterations)
                        for name, binary in order}
        off, on = measurements["off"], measurements["on"]
        off_ms, on_ms = float(off["total_ms"]), float(on["total_ms"])
        off_times.append(off_ms)
        on_times.append(on_ms)
        percentage = 100 * (on_ms / off_ms - 1) if off_ms > 0 else float("nan")
        percentages.append(percentage)
        writer.writerow((args.planner, seed, off_ms, on_ms, percentage,
                         off["best_cost"] != "inf", on["best_cost"] != "inf"))
    median_off, median_on = statistics.median(off_times), statistics.median(on_times)
    print(f"median_off_ms={median_off:.6f} median_on_ms={median_on:.6f} "
          f"median_overhead_pct={100 * (median_on / median_off - 1):.3f}", file=sys.stderr)


if __name__ == "__main__":
    main()

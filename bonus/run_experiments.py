"""Run the Panda matrix sequentially and publish one directory per outcome"""

import argparse
import csv
import fcntl
import hashlib
import json
import math
from pathlib import Path
import platform
import subprocess
import tempfile

BONUS = Path(__file__).resolve().parent
ROOT = BONUS.parent
PLANNERS = ("vamp_fcit", "vamp_aorrtc", "vamp_rrtc")
TIMEOUTS = {"table_pick": 10, "bookshelf_small": 100, "cage": 100}
HEADER = "planner scene_id dim seed run_id iter elapsed_ms best_cost clearance smoothness collision_checks nodes_expanded peak_memory_kb".split()
PROFILE = "planner problem_id seed total_ms cc_ms cc_calls cc_fraction".split()
ITERATIONS = 5000
SAMPLES = 100000
VOLATILE_PROVENANCE = ("ram",)


def matrix(pilot):
    for env, timeout in TIMEOUTS.items():
        for index in range(1, 2 if pilot else 6):
            problem = BONUS / "problems" / f"{env}_{index:02}.prob"
            if not problem.is_file():
                raise ValueError(f"Missing problem {problem}")
            for planner in PLANNERS:
                for seed in range(1 if pilot else 50):
                    yield problem, planner, seed, timeout


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_provenance(binary):
    binary = binary.resolve()
    if not binary.is_file():
        raise ValueError(f"Benchmark binary not found: {binary}")
    if binary.name != "imp_bonus_bench":
        raise ValueError(f"Expected imp_bonus_bench executable, got {binary}")
    cache = binary.parent.parent / "CMakeCache.txt"
    flags = binary.parent / "CMakeFiles/imp_bonus_bench.dir/flags.make"
    if not cache.is_file() or not flags.is_file():
        raise ValueError(
            f"Missing CMake build provenance ({cache} and {flags} are required); "
            "use a binary from a Release profiler ON build directory such as "
            "build-panda-on/bonus/imp_bonus_bench"
        )
    cache_lines = cache.read_text().splitlines()
    if "CMAKE_BUILD_TYPE:STRING=Release" not in cache_lines:
        raise ValueError("The batch requires a Release build (CMAKE_BUILD_TYPE=Release)")
    if "VAMP_CC_PROFILE:BOOL=ON" not in cache_lines:
        raise ValueError("The batch requires the profiler ON build (VAMP_CC_PROFILE=ON)")
    compile_flags = flags.read_text()
    cxx_flags, cxx_defines = [], []
    for line in compile_flags.splitlines():
        if line.startswith("CXX_FLAGS ="):
            cxx_flags.extend(line.split("=", 1)[1].split())
        elif line.startswith("CXX_DEFINES ="):
            cxx_defines.extend(line.split("=", 1)[1].split())
    optimizations = [flag for flag in cxx_flags if flag.startswith("-O")]
    if optimizations[-1:] != ["-O3"] or "-DNDEBUG" not in cxx_flags:
        raise ValueError(f"Expected Release compile flags (-O3 -DNDEBUG) in {flags}")
    if "-DVAMP_CC_PROFILE=1" not in cxx_defines:
        raise ValueError(f"Expected profiler ON compile definition (-DVAMP_CC_PROFILE=1) in {flags}")
    keys = ("CMAKE_BUILD_TYPE:", "VAMP_CC_PROFILE:", "VAMP_ARCH:", "CMAKE_CXX_COMPILER:")
    return [line for line in cache_lines if line.startswith(keys)], compile_flags, True


def provenance(binary, runs):
    build_cache, compile_flags, profile_enabled = build_provenance(binary)
    revision = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    cpu = Path("/proc/cpuinfo").read_text().splitlines()
    memory = Path("/proc/meminfo").read_text().splitlines()
    return dict(build_cache=build_cache,
                compile_flags=compile_flags,
                os_release=Path("/etc/os-release").read_text(), revision=revision,
                binary_sha256=digest(binary), runner_sha256=digest(Path(__file__)),
                problems={p.stem: digest(p) for p in sorted({r[0] for r in runs})},
                planners=list(PLANNERS), runs=len(runs), seeds=sorted({r[2] for r in runs}),
                timeouts=TIMEOUTS, max_iterations=ITERATIONS, max_samples=SAMPLES,
                profile_enabled=profile_enabled, system=platform.platform(), machine=platform.node(),
                cpu=next((s for s in cpu if s.startswith("model name")), platform.machine()),
                ram=next(s for s in memory if s.startswith("MemTotal")),
                compiler=subprocess.check_output(["c++", "--version"], text=True).splitlines()[0])


def resume_key(record):
    if not isinstance(record, dict):
        raise ValueError("Invalid manifest provenance")
    stable = {key: value for key, value in record.items() if key not in VOLATILE_PROVENANCE}
    return json.dumps(stable, sort_keys=True)


def one_row(path, header):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        rows = list(reader)
        if reader.fieldnames != header or len(rows) != 1 or None in rows[0] or None in rows[0].values():
            raise ValueError(f"Invalid single-row CSV: {path}")
        return rows[0]


def validate(directory, problem, planner, seed):
    row = one_row(directory / "run.csv", HEADER)
    profile = one_row(directory / "run.csv.profile.csv", PROFILE)
    meta = json.loads((directory / "run.csv.meta").read_text())
    expected = dict(problem=problem.stem, planner=planner, seed=seed, run_id=seed,
                    max_iterations=ITERATIONS, max_samples=SAMPLES)
    if (not isinstance(meta, dict) or meta.get("profile_enabled") is not True
            or any(meta.get(k) != v for k, v in expected.items())):
        raise ValueError("Metadata identity or settings mismatch")
    if [row[k] for k in HEADER[:5]] != [planner, problem.stem, "7", str(seed), str(seed)] or (
            [profile[k] for k in PROFILE[:3]] != [planner, problem.stem, str(seed)]):
        raise ValueError("CSV identity mismatch")
    total, cc, fraction = (float(profile[k]) for k in ("total_ms", "cc_ms", "cc_fraction"))
    if not (0 <= cc <= total and math.isfinite(total) and 0 <= fraction <= 1
            and total == meta["final_elapsed_ms"] and math.isclose(cc, total * fraction,
                abs_tol=2e-6 + total * 0.00000051)):
        raise ValueError("Invalid collision timings")
    cost = float(row["best_cost"])
    first = meta["first_solution_ms"]
    elapsed = float(row["elapsed_ms"])
    first_calls = int(row["collision_checks"])
    calls = int(profile["cc_calls"])
    if not (0 <= elapsed <= total and 0 <= first_calls <= calls) or (calls == 0 and cc > 0):
        raise ValueError("Invalid elapsed time or collision count")
    if first is None and (cost == math.inf and elapsed == total and meta["final_cost"] is None
                          and int(row["iter"]) == meta["final_iterations"]
                          and first_calls == calls):
        return "unsolved"
    if first is not None and first_calls == 0:
        raise ValueError("Solved path has no profiled collision checks")
    if (first == elapsed and math.isfinite(cost) and cost >= 0
            and int(row["iter"]) == meta["first_solution_iter"]
            and first_calls == meta["first_cc_calls"]
            and type(meta["final_cost"]) in (int, float) and math.isfinite(meta["final_cost"])):
        return "solved"
    raise ValueError("Inconsistent first-solution metrics")


def execute(binary, root, problem, planner, seed, timeout):
    dest = root / problem.stem / planner / str(seed)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        status = (dest / "status").read_text().strip()
        if status == "timeout" and set(dest.iterdir()) == {dest / "status"}:
            return status
        if validate(dest, problem, planner, seed) != status:
            raise ValueError(f"Inconsistent saved status in {dest}")
        return status
    with tempfile.TemporaryDirectory(dir=root) as temp:
        work = Path(temp) / "run"
        work.mkdir()
        command = [str(binary), "--problem", str(problem), "--planner", planner, "--seed", str(seed),
                   "--run-id", str(seed), "--max-iterations", str(ITERATIONS),
                   "--max-samples", str(SAMPLES), "--out", str(work / "run.csv")]
        try:
            subprocess.run(command, check=True, timeout=timeout)
            status = validate(work, problem, planner, seed)
        except subprocess.TimeoutExpired:
            work = Path(temp) / "timeout"
            work.mkdir()
            status = "timeout"
        (work / "status").write_text(status + "\n")
        work.rename(dest)
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--binary", type=Path, default=ROOT / "build-panda-on/bonus/imp_bonus_bench")
    parser.add_argument("--output", type=Path, default=ROOT / "build-panda-results")
    args = parser.parse_args()
    runs = list(matrix(args.pilot))
    print(f"runs={len(runs)}")
    if args.dry_run:
        for problem, planner, seed, timeout in runs:
            print(problem.stem, planner, seed, timeout)
        return
    root = args.output.resolve() / ("pilot" if args.pilot else "full")
    if root.is_relative_to(ROOT / "results"):
        raise ValueError("Choose an output location outside Phase 1 results")
    binary = args.binary.resolve()
    snapshot = json.dumps(provenance(binary, runs), indent=2) + "\n"
    current = json.loads(snapshot)
    root.mkdir(parents=True, exist_ok=True)
    with (root / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        manifest = root / "manifest.json"
        if manifest.exists():
            if resume_key(json.loads(manifest.read_text())) != resume_key(current):
                raise ValueError("Resume provenance mismatch")
        elif any(p.name not in (".lock", ".manifest.tmp") for p in root.iterdir()):
            raise ValueError("Existing outputs without a manifest")
        else:
            pending = root / ".manifest.tmp"
            pending.write_text(snapshot)
            pending.replace(manifest)
        inventory = []
        for i, run in enumerate(runs, 1):
            try:
                status = execute(binary, root, *run)
            except (OSError, ValueError, KeyError, csv.Error, subprocess.CalledProcessError) as error:
                with (root / "errors.jsonl").open("a") as stream:
                    print(json.dumps(dict(problem=run[0].stem, planner=run[1], seed=run[2],
                                          error=str(error))), file=stream)
                raise SystemExit(f"Operational error at {run}: {error}") from error
            inventory.append((run[0].stem, run[1], run[2], run[3], status))
            print(f"{i}/{len(runs)} {run[0].stem} {run[1]} seed={run[2]} {status}", flush=True)
        pending = root / ".inventory.tmp"
        with pending.open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(("problem", "planner", "seed", "timeout_s", "status"))
            writer.writerows(inventory)
        pending.replace(root / "inventory.csv")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Automated Phase 1 (§I.9) acceptance verifier."""

from __future__ import annotations

import argparse
import csv
import importlib.util
import itertools
import json
import math
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

REQUIRED_CTEST_SUITES = ("KdTree", "Collision", "Sampler", "Tree", "RRTStar")
PYTHON_TEST_SUITES = (
    ("test_tune_as14.py", ("-B", "tests/test_tune_as14.py", "-v")),
    ("analysis/tests", ("-B", "-m", "unittest", "discover", "-s", "analysis/tests", "-v")),
    ("test_run_experiments.py", ("-B", "tests/test_run_experiments.py", "-v")),
    ("test_as13_workflow.py", ("-B", "tests/test_as13_workflow.py", "-v")),
    ("test_profile.py", ("-B", "tests/test_profile.py", "-v")),
    ("test_verify_phase1.py", ("-B", "tests/test_verify_phase1.py", "-v")),
)

AS14_TABLES = (
    "as14_tuning.csv",
    "as14_summary.csv",
    "as14_scene_summary.csv",
)

AS11_REQUIRED_TABLES = (
    "as11_summary.csv",
    "as11_summary.tex",
    "as11_mann_whitney.csv",
    "as11_mann_whitney.tex",
    "as11_optimality_gap.csv",
    "as11_optimality_gap.tex",
    "as11_runs.csv",
    "as11_time_series.csv",
)

AS11_RUNS_COLUMNS = (
    "experiment", "scene_id", "dim", "planner", "seed", "run_id",
    "budget_ms", "elapsed_ms", "cost", "solved", "first_solution_ms",
    "iter", "clearance", "smoothness", "peak_memory_kb",
    "collision_checks", "nodes_expanded",
)

MW_COLUMNS = (
    "scene_id", "dim", "family", "metric",
    "configuration_a", "configuration_b", "n_a", "n_b", "u", "p_value",
)
MW_METRICS = ("cost", "first_solution_ms")

AS12_VIDEO_FILES = (
    "c1_a_informed_seed7.mp4",
    "c1_a_informed_seed7.png",
    "c2_w06_informed_seed7.mp4",
    "c2_w06_informed_seed7.png",
)

PROFILING_TARGETS = (
    ("c1_b_informed_rrt_star_seed0", "c1_b", 2),
    ("c2_w02_informed_rrt_star_seed0", "c2_w02", 2),
    ("c3_4d_a_informed_rrt_star_seed0", "c3_4d_a", 4),
)
PROFILING_META_KEYS = (
    "command", "planner", "scene", "seed", "build_type", "time_ms", "perf_event"
)
MAX_PERF_DATA_BYTES = 10 * 1024 * 1024
RUNS_PER_INSTANCE = 50
SHA256_LINE_RE = re.compile(r"^[0-9a-fA-F]{64}\s+\S+$")


def _load_module_from_path(
    path: Path, unique_name: str, extra_sys_path: Path | None = None
) -> Any:
    """Import a Python file dynamically without leaking module state."""
    spec = importlib.util.spec_from_file_location(unique_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load module spec from {path}")
    module = importlib.util.module_from_spec(spec)
    saved_modules = {
        key: sys.modules.get(key)
        for key in ("as14_selected", "experiments")
    }
    added_path = False
    if extra_sys_path is not None:
        sys.path.insert(0, str(extra_sys_path))
        added_path = True
    try:
        sys.modules.pop("as14_selected", None)
        sys.modules.pop("experiments", None)
        spec.loader.exec_module(module)
        return module
    finally:
        if added_path:
            sys.path.pop(0)
        for key, prev in saved_modules.items():
            if prev is None:
                sys.modules.pop(key, None)
            else:
                sys.modules[key] = prev


def _load_benchmark_spec(
    root: Path,
) -> tuple[dict[int, tuple[str, ...]], tuple[str, ...], dict[str, Any], str]:
    """Load SCENES, PLANNERS, ABLATION, INFORMED from root/scripts/experiments.py."""
    candidate = root / "scripts" / "experiments.py"
    if not candidate.is_file():
        candidate = Path(__file__).resolve().parent / "experiments.py"
    mod = _load_module_from_path(
        candidate, "_verify_phase1_experiments", extra_sys_path=candidate.parent
    )
    scenes = {int(dim): tuple(names) for dim, names in mod.SCENES.items()}
    planners = tuple(mod.PLANNERS)
    ablation = dict(mod.ABLATION)
    informed = str(getattr(mod, "INFORMED", "informed_rrt_star"))
    return scenes, planners, ablation, informed


def _check_nonempty_file(
    path: Path, label: str, *, require_text: bool = False, max_bytes: int | None = None
) -> tuple[bool, int, str | None]:
    if not path.is_file():
        return False, 0, f"Missing {label}: {path}"
    size = path.stat().st_size
    if size <= 0:
        return False, size, f"Empty {label}: {path}"
    if max_bytes is not None and size > max_bytes:
        return False, size, f"{label} exceeds {max_bytes} bytes ({size} bytes): {path}"
    if require_text:
        try:
            content = path.read_text(encoding="utf-8")
        except OSError as exc:
            return False, size, f"Unable to read {label} ({path}): {exc}"
        if not content.strip():
            return False, size, f"Blank {label}: {path}"
    return True, size, None


def _read_csv(
    path: Path, required_columns: tuple[str, ...], label: str
) -> tuple[list[str], list[dict[str, str]], list[str]]:
    ok, _, err = _check_nonempty_file(path, label)
    if not ok:
        return [], [], [err]  # type: ignore[list-item]
    try:
        with path.open(newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            fieldnames = list(reader.fieldnames or [])
            missing_cols = [c for c in required_columns if c not in fieldnames]
            if missing_cols:
                return fieldnames, [], [
                    f"{label} ({path}) missing required columns: {', '.join(missing_cols)}"
                ]
            rows = list(reader)
    except (OSError, csv.Error, UnicodeDecodeError) as exc:
        return [], [], [f"Failed to parse {label} ({path}): {exc}"]
    if not rows:
        return fieldnames, [], [f"{label} ({path}) has 0 data rows"]
    return fieldnames, rows, []


def _expected_figures(scenes_by_dim: dict[int, tuple[str, ...]]) -> list[str]:
    names: list[str] = []
    for dim in sorted(scenes_by_dim):
        for scene in scenes_by_dim[dim]:
            names.append(f"{scene}_cost_time.pdf")
            names.append(f"{scene}_success_time.pdf")
            if dim == 2:
                names.append(f"{scene}_gap.pdf")
    names.extend(["runtime_loglog.pdf", "c1_b_ablation.pdf"])
    return names


def _tail_text(stdout: str, stderr: str, max_lines: int = 8) -> str:
    combined = "\n".join(part for part in (stdout.strip(), stderr.strip()) if part)
    lines = combined.splitlines()
    if len(lines) > max_lines:
        lines = lines[-max_lines:]
    return " | ".join(lines)


def _run_subprocess(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)


def _check_criterion_1(
    root: Path,
    *,
    run_tests: bool,
    build_dir: Path | None,
    use_docker_tests: bool,
) -> dict[str, Any]:
    details: list[str] = []
    errors: list[str] = []

    selected_path = root / "scripts" / "as14_selected.py"
    if not selected_path.is_file():
        errors.append(f"Missing AS14 selection file: {selected_path}")
    else:
        try:
            sel = _load_module_from_path(
                selected_path, "_verify_phase1_as14_selected", extra_sys_path=selected_path.parent
            )
            status = getattr(sel, "STATUS", None)
            if status != "selected":
                errors.append(f"scripts/as14_selected.py STATUS={status!r} (expected 'selected')")
            else:
                details.append("scripts/as14_selected.py STATUS == 'selected'")
        except Exception as exc:
            errors.append(f"Failed to load {selected_path}: {exc}")

    for table_name in AS14_TABLES:
        table_path = root / "results" / "tables" / table_name
        _, rows, csv_errs = _read_csv(table_path, (), table_name)
        if csv_errs:
            errors.extend(csv_errs)
        else:
            details.append(f"{table_name}: {len(rows)} rows")

    if not run_tests:
        details.append("Test execution skipped (--run-tests not set)")
    else:
        raw_build = Path("build-docker") if build_dir is None else Path(build_dir)
        build_path = raw_build if raw_build.is_absolute() else (root / raw_build)
        container_build_dir: str | None = None
        if use_docker_tests:
            if not raw_build.is_absolute():
                container_build_dir = raw_build.as_posix()
            elif build_path.is_relative_to(root):
                container_build_dir = build_path.relative_to(root).as_posix()
            else:
                errors.append(
                    f"--build-dir ({build_path}) must reside inside --root ({root}) when using --use-docker-tests"
                )

        if not build_path.is_dir():
            errors.append(f"CTest build directory not found: {build_path}")
        elif not use_docker_tests or container_build_dir is not None:
            target_dir = container_build_dir if use_docker_tests else str(build_path)
            prefix = ["docker", "compose", "run", "--rm", "dev"] if use_docker_tests else []

            def run_cmd(cmd: list[str], label: str) -> subprocess.CompletedProcess[str] | None:
                full = [*prefix, *cmd]
                try:
                    proc = _run_subprocess(full, root)
                except OSError as exc:
                    errors.append(f"Failed to invoke {label}: {exc}")
                    return None
                if proc.returncode != 0:
                    tail = _tail_text(proc.stdout, proc.stderr)
                    errors.append(f"{label} failed (rc={proc.returncode}): {tail}")
                return proc

            ctest_list = run_cmd(["ctest", "--test-dir", str(target_dir), "-N"], "ctest -N")
            if ctest_list is not None and ctest_list.returncode == 0:
                missing_suites = [
                    suite for suite in REQUIRED_CTEST_SUITES
                    if not re.search(rf"Test\s+#\d+:\s+{re.escape(suite)}", ctest_list.stdout)
                ]
                if missing_suites:
                    errors.append(
                        f"Missing required §I.8 CTest suites in {target_dir}: {', '.join(missing_suites)}"
                    )
                else:
                    details.append(f"CTest suites registered: {', '.join(REQUIRED_CTEST_SUITES)}")

            ctest_exec = run_cmd(
                ["ctest", "--test-dir", str(target_dir), "--no-tests=error", "--output-on-failure"],
                "ctest",
            )
            if ctest_exec is not None and ctest_exec.returncode == 0:
                details.append(f"CTest passed ({target_dir})")

            py_exe = "python3" if use_docker_tests else sys.executable
            for label, args in PYTHON_TEST_SUITES:
                rel_target = args[-2] if args[-1] == "-v" else args[-1]
                if not (root / rel_target).exists():
                    errors.append(f"Missing Python test target: {root / rel_target}")
                    continue
                proc = run_cmd([py_exe, *args], f"python {label}")
                if proc is not None and proc.returncode == 0:
                    details.append(f"Python tests passed: {label}")

    return {
        "id": 1,
        "name": "Tests & AS14",
        "status": "FAIL" if errors else "PASS",
        "details": details,
        "errors": errors,
    }


def _validate_as11_runs(
    runs_csv: Path,
    scenes_by_dim: dict[int, tuple[str, ...]],
    planners: tuple[str, ...],
    ablation: dict[str, Any],
    informed: str,
) -> tuple[list[str], list[str]]:
    details: list[str] = []
    errors: list[str] = []

    _, rows, csv_errs = _read_csv(runs_csv, AS11_RUNS_COLUMNS, "as11_runs.csv")
    if csv_errs:
        return details, csv_errs

    dim_by_scene = {scene: dim for dim, names in scenes_by_dim.items() for scene in names}
    expected_main = len(dim_by_scene) * len(planners) * RUNS_PER_INSTANCE
    expected_ablation = len(ablation) * RUNS_PER_INSTANCE
    expected_total = expected_main + expected_ablation
    expected_seeds = set(range(RUNS_PER_INSTANCE))
    expected_ablation_exps = {f"ablation_{variant}" for variant in ablation}

    main_seeds: dict[tuple[str, str], set[int]] = {}
    ablation_seeds: dict[str, set[int]] = {}
    main_count = 0
    ablation_count = 0
    unexpected_count = 0

    for idx, row in enumerate(rows, start=2):
        exp = row["experiment"]
        scene = row["scene_id"]
        planner = row["planner"]
        try:
            seed = int(row["seed"])
            dim = int(row["dim"])
        except ValueError:
            errors.append(f"{runs_csv}:{idx} invalid integer seed/dim")
            continue

        if exp == "main":
            main_count += 1
            if scene not in dim_by_scene or planner not in planners:
                unexpected_count += 1
                continue
            if dim != dim_by_scene[scene]:
                errors.append(f"{runs_csv}:{idx} dim={dim} mismatches {scene} ({dim_by_scene[scene]})")
                continue
            bucket = main_seeds.setdefault((scene, planner), set())
            if seed in bucket:
                errors.append(f"{runs_csv}:{idx} duplicate main seed {seed} for ({scene}, {planner})")
            bucket.add(seed)
        elif exp in expected_ablation_exps:
            ablation_count += 1
            if scene != "c1_b" or planner != informed or dim != 2:
                unexpected_count += 1
                continue
            bucket = ablation_seeds.setdefault(exp, set())
            if seed in bucket:
                errors.append(f"{runs_csv}:{idx} duplicate ablation seed {seed} for {exp}")
            bucket.add(seed)
        else:
            unexpected_count += 1

    if unexpected_count:
        errors.append(f"{runs_csv} contains {unexpected_count} unexpected experiment/scene/planner rows")
    if len(rows) != expected_total:
        errors.append(f"{runs_csv} has {len(rows)} rows (expected {expected_total})")
    if main_count != expected_main:
        errors.append(f"{runs_csv} has {main_count} main rows (expected {expected_main})")
    if ablation_count != expected_ablation:
        errors.append(f"{runs_csv} has {ablation_count} ablation rows (expected {expected_ablation})")

    for scene in dim_by_scene:
        for planner in planners:
            seen = main_seeds.get((scene, planner), set())
            if seen != expected_seeds:
                missing = sorted(expected_seeds - seen)
                errors.append(
                    f"{runs_csv} main ({scene}, {planner}) has {len(seen)}/50 seeds"
                    + (f" (missing e.g. {missing[:3]})" if missing else "")
                )

    for exp in sorted(expected_ablation_exps):
        seen = ablation_seeds.get(exp, set())
        if seen != expected_seeds:
            missing = sorted(expected_seeds - seen)
            errors.append(
                f"{runs_csv} {exp} (c1_b, {informed}) has {len(seen)}/50 seeds"
                + (f" (missing e.g. {missing[:3]})" if missing else "")
            )

    if not errors:
        details.append(
            f"{runs_csv.name}: {len(rows)} runs ({main_count} main + {ablation_count} ablation, 50 seeds/instance)"
        )
    return details, errors


def _check_criterion_2(
    root: Path,
    scenes_by_dim: dict[int, tuple[str, ...]],
    planners: tuple[str, ...],
    ablation: dict[str, Any],
    informed: str,
) -> dict[str, Any]:
    details: list[str] = []
    errors: list[str] = []

    sha_path = root / "results" / "datasets" / "SHA256SUMS"
    ok, _, err = _check_nonempty_file(sha_path, "SHA256SUMS", require_text=True)
    if not ok:
        errors.append(err)  # type: ignore[arg-type]
    else:
        lines = [ln.strip() for ln in sha_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        invalid = [ln for ln in lines if not SHA256_LINE_RE.match(ln)]
        if not lines or invalid:
            errors.append(f"Invalid SHA256SUMS entries in {sha_path}: {invalid[:2]}")
        else:
            details.append(f"SHA256SUMS valid ({len(lines)} checksum entry)")

    runs_details, runs_errors = _validate_as11_runs(
        root / "results" / "tables" / "as11_runs.csv",
        scenes_by_dim,
        planners,
        ablation,
        informed,
    )
    details.extend(runs_details)
    errors.extend(runs_errors)

    return {
        "id": 2,
        "name": "AS13 Dataset & 50 runs/instance",
        "status": "FAIL" if errors else "PASS",
        "details": details,
        "errors": errors,
    }


def _validate_mann_whitney(
    mw_csv: Path,
    scenes_by_dim: dict[int, tuple[str, ...]],
    planners: tuple[str, ...],
    ablation: dict[str, Any],
) -> tuple[list[str], list[str]]:
    details: list[str] = []
    errors: list[str] = []

    _, rows, csv_errs = _read_csv(mw_csv, MW_COLUMNS, "as11_mann_whitney.csv")
    if csv_errs:
        return details, csv_errs

    seen_main: set[tuple[str, str, frozenset[str]]] = set()
    seen_ablation: set[tuple[str, str, frozenset[str]]] = set()
    invalid_p_rows = 0

    for idx, row in enumerate(rows, start=2):
        raw_p = (row["p_value"] or "").strip()
        try:
            p_val = float(raw_p)
        except ValueError:
            p_val = math.nan
        if not math.isfinite(p_val) or not (0.0 <= p_val <= 1.0):
            invalid_p_rows += 1
            if invalid_p_rows <= 5:
                errors.append(f"{mw_csv}:{idx} invalid p_value={row['p_value']!r}")

        metric = row["metric"]
        family = row["family"]
        cfg_a = row["configuration_a"]
        cfg_b = row["configuration_b"]
        if metric not in MW_METRICS:
            errors.append(f"{mw_csv}:{idx} unexpected metric {metric!r}")
            continue
        if cfg_a == cfg_b:
            errors.append(f"{mw_csv}:{idx} identical configurations {cfg_a!r}")
            continue

        key = (row["scene_id"], metric, frozenset((cfg_a, cfg_b)))
        if family == "main":
            if key in seen_main:
                errors.append(f"{mw_csv}:{idx} duplicate main comparison {key}")
            seen_main.add(key)
        elif family == "ablation":
            if key in seen_ablation:
                errors.append(f"{mw_csv}:{idx} duplicate ablation comparison {key}")
            seen_ablation.add(key)
        else:
            errors.append(f"{mw_csv}:{idx} unexpected family {family!r}")

    if invalid_p_rows > 5:
        errors.append(f"{mw_csv} had {invalid_p_rows} rows with invalid p_value")

    all_scenes = [scene for dim in sorted(scenes_by_dim) for scene in scenes_by_dim[dim]]
    expected_main = {
        (scene, metric, frozenset(pair))
        for scene in all_scenes
        for pair in itertools.combinations(planners, 2)
        for metric in MW_METRICS
    }
    missing_main = expected_main - seen_main
    if missing_main:
        errors.append(
            f"{mw_csv} missing {len(missing_main)}/{len(expected_main)} main comparisons"
        )

    ablation_cfgs = [f"ablation_{v}" for v in ablation]
    expected_ablation = {
        ("c1_b", metric, frozenset(pair))
        for pair in itertools.combinations(ablation_cfgs, 2)
        for metric in MW_METRICS
    }
    missing_ablation = expected_ablation - seen_ablation
    if missing_ablation:
        errors.append(
            f"{mw_csv} missing {len(missing_ablation)}/{len(expected_ablation)} ablation comparisons"
        )

    if not errors:
        details.append(
            f"{mw_csv.name}: {len(rows)} rows ({len(seen_main)} main + {len(seen_ablation)} ablation), all p_values finite in [0, 1]"
        )
    return details, errors


def _validate_as11_tables_and_figures(
    tables_dir: Path,
    figures_dir: Path,
    scenes_by_dim: dict[int, tuple[str, ...]],
    planners: tuple[str, ...],
    ablation: dict[str, Any],
) -> tuple[list[str], list[str]]:
    details: list[str] = []
    errors: list[str] = []

    for fname in AS11_REQUIRED_TABLES:
        path = tables_dir / fname
        if fname.endswith(".csv"):
            _, rows, csv_errs = _read_csv(path, (), fname)
            if csv_errs:
                errors.extend(csv_errs)
            elif fname not in ("as11_runs.csv", "as11_mann_whitney.csv"):
                details.append(f"{fname}: {len(rows)} rows")
        else:
            ok, size, err = _check_nonempty_file(path, fname, require_text=True)
            if not ok:
                errors.append(err)  # type: ignore[arg-type]
            else:
                details.append(f"{fname}: {size} bytes")

    mw_details, mw_errors = _validate_mann_whitney(
        tables_dir / "as11_mann_whitney.csv", scenes_by_dim, planners, ablation
    )
    details.extend(mw_details)
    errors.extend(mw_errors)

    expected_pdfs = _expected_figures(scenes_by_dim)
    missing_pdfs: list[str] = []
    for pdf_name in expected_pdfs:
        ok, _, err = _check_nonempty_file(figures_dir / pdf_name, f"figure {pdf_name}")
        if not ok:
            missing_pdfs.append(pdf_name)
            if len(missing_pdfs) <= 5:
                errors.append(err)  # type: ignore[arg-type]
    if len(missing_pdfs) > 5:
        errors.append(f"{len(missing_pdfs)}/{len(expected_pdfs)} PDF figures missing or empty in {figures_dir}")
    if not missing_pdfs:
        details.append(f"All {len(expected_pdfs)} figure PDFs present and non-empty")

    return details, errors


def _check_criterion_3(
    root: Path,
    scenes_by_dim: dict[int, tuple[str, ...]],
    planners: tuple[str, ...],
    ablation: dict[str, Any],
) -> dict[str, Any]:
    details, errors = _validate_as11_tables_and_figures(
        root / "results" / "tables",
        root / "results" / "figures",
        scenes_by_dim,
        planners,
        ablation,
    )
    return {
        "id": 3,
        "name": "AS11 Tables, Figures & p-values",
        "status": "FAIL" if errors else "PASS",
        "details": details,
        "errors": errors,
    }


def _validate_profiling_dir(
    prof_root: Path, dir_name: str, expected_scene: str, expected_dim: int
) -> tuple[str | None, list[str]]:
    errors: list[str] = []
    subdir = prof_root / dir_name
    if not subdir.is_dir():
        return None, [f"Missing profiling directory: {subdir}"]

    ok_data, data_size, err_data = _check_nonempty_file(
        subdir / "perf.data", f"{dir_name}/perf.data", max_bytes=MAX_PERF_DATA_BYTES
    )
    if not ok_data:
        errors.append(err_data)  # type: ignore[arg-type]

    ok_rep, _, err_rep = _check_nonempty_file(
        subdir / "perf_report.txt", f"{dir_name}/perf_report.txt", require_text=True
    )
    if not ok_rep:
        errors.append(err_rep)  # type: ignore[arg-type]

    meta_path = subdir / "metadata.json"
    ok_meta, _, err_meta = _check_nonempty_file(meta_path, f"{dir_name}/metadata.json", require_text=True)
    if not ok_meta:
        errors.append(err_meta)  # type: ignore[arg-type]
        return None, errors

    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, [*errors, f"Invalid JSON in {meta_path}: {exc}"]
    if not isinstance(meta, dict):
        return None, [*errors, f"Expected JSON object in {meta_path}"]

    missing_keys = [k for k in PROFILING_META_KEYS if k not in meta]
    if missing_keys:
        errors.append(f"{meta_path} missing required keys: {', '.join(missing_keys)}")
        return None, errors

    cmd = meta["command"]
    if not isinstance(cmd, list) or not cmd or not all(isinstance(x, str) and x for x in cmd):
        errors.append(f"{meta_path} invalid 'command'")
    if meta["planner"] != "informed_rrt_star":
        errors.append(f"{meta_path} planner={meta['planner']!r} (expected 'informed_rrt_star')")
    if not isinstance(meta["scene"], str) or expected_scene not in meta["scene"]:
        errors.append(f"{meta_path} scene={meta['scene']!r} does not match {expected_scene!r}")
    if "scene_id" in meta and meta["scene_id"] != expected_scene:
        errors.append(f"{meta_path} scene_id={meta['scene_id']!r} (expected {expected_scene!r})")
    if "dim" in meta and (type(meta["dim"]) is not int or meta["dim"] != expected_dim):
        errors.append(f"{meta_path} dim={meta['dim']!r} (expected {expected_dim})")
    if type(meta["seed"]) is not int or meta["seed"] != 0:
        errors.append(f"{meta_path} seed={meta['seed']!r} (expected 0)")
    if meta["build_type"] != "Release":
        errors.append(f"{meta_path} build_type={meta['build_type']!r} (expected 'Release')")
    time_ms = meta["time_ms"]
    if type(time_ms) not in (int, float) or isinstance(time_ms, bool) or not math.isfinite(time_ms) or time_ms <= 0:
        errors.append(f"{meta_path} invalid time_ms={time_ms!r}")
    if not isinstance(meta["perf_event"], str) or not meta["perf_event"].strip():
        errors.append(f"{meta_path} empty perf_event")

    if errors:
        return None, errors
    return f"{dir_name}: perf.data={data_size}B, event={meta['perf_event']}", []


def _check_criterion_4(root: Path, videos_dir: Path | None) -> dict[str, Any]:
    details: list[str] = []
    errors: list[str] = []

    for rel, label in (
        ("scripts/make_demo_videos.sh", "scripts/make_demo_videos.sh"),
        ("analysis/animate.py", "analysis/animate.py"),
    ):
        ok, _, err = _check_nonempty_file(root / rel, label, require_text=True)
        if not ok:
            errors.append(err)  # type: ignore[arg-type]

    effective_videos_dir = (root / "results" / "videos") if videos_dir is None else Path(videos_dir)
    if not effective_videos_dir.is_dir():
        errors.append(
            f"Missing AS12 videos directory: {effective_videos_dir} "
            "(run scripts/make_demo_videos.sh or pass --videos-dir)"
        )
    else:
        missing_videos = []
        for fname in AS12_VIDEO_FILES:
            ok, _, err = _check_nonempty_file(effective_videos_dir / fname, f"AS12 artifact {fname}")
            if not ok:
                missing_videos.append(fname)
                errors.append(f"{err} (run scripts/make_demo_videos.sh or pass --videos-dir)")
        if not missing_videos:
            details.append(f"AS12 demo outputs present in {effective_videos_dir}: {', '.join(AS12_VIDEO_FILES)}")

    prof_root = root / "results" / "profiling"
    ok_readme, _, err_readme = _check_nonempty_file(
        prof_root / "README.md", "results/profiling/README.md", require_text=True
    )
    if not ok_readme:
        errors.append(err_readme)  # type: ignore[arg-type]
    else:
        details.append("results/profiling/README.md present")

    for dir_name, scene_id, dim in PROFILING_TARGETS:
        summary, prof_errs = _validate_profiling_dir(prof_root, dir_name, scene_id, dim)
        if prof_errs:
            errors.extend(prof_errs)
        elif summary is not None:
            details.append(summary)

    return {
        "id": 4,
        "name": "AS12 Animation & AS15 Profiling",
        "status": "FAIL" if errors else "PASS",
        "details": details,
        "errors": errors,
    }


def _check_criterion_5(
    repro_dir: Path | None,
    scenes_by_dim: dict[int, tuple[str, ...]],
    planners: tuple[str, ...],
    ablation: dict[str, Any],
    informed: str,
) -> dict[str, Any]:
    if repro_dir is None:
        return {
            "id": 5,
            "name": "Clean-clone Reproducibility",
            "status": "SKIP",
            "details": ["Reproducibility check skipped (--repro-dir not provided)"],
            "errors": [],
        }

    details: list[str] = []
    errors: list[str] = []
    repro_path = Path(repro_dir)
    if not repro_path.is_dir():
        return {
            "id": 5,
            "name": "Clean-clone Reproducibility",
            "status": "FAIL",
            "details": details,
            "errors": [f"Reproducibility directory not found: {repro_path}"],
        }

    expected_total = (
        sum(len(names) for names in scenes_by_dim.values()) * len(planners) * RUNS_PER_INSTANCE
        + len(ablation) * RUNS_PER_INSTANCE
    )

    manifest_path = repro_path / "results" / "raw" / "as13_manifest.json"
    ok_manifest, _, err_manifest = _check_nonempty_file(manifest_path, "repro as13_manifest.json", require_text=True)
    if not ok_manifest:
        errors.append(err_manifest)  # type: ignore[arg-type]
    else:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"Invalid JSON in {manifest_path}: {exc}")
        else:
            if not isinstance(manifest, dict):
                errors.append(f"Expected JSON object in {manifest_path}")
            else:
                if manifest.get("mode") != "full":
                    errors.append(f"{manifest_path} mode={manifest.get('mode')!r} (expected 'full')")
                runs = manifest.get("runs")
                if not isinstance(runs, list):
                    errors.append(f"{manifest_path} 'runs' must be a list")
                elif len(runs) != expected_total:
                    errors.append(
                        f"{manifest_path} has {len(runs)} runs (expected {expected_total})"
                    )
                else:
                    details.append(f"as13_manifest.json: mode=full, {len(runs)} runs")

    env_path = repro_path / "results" / "env.txt"
    ok_env, _, err_env = _check_nonempty_file(env_path, "repro env.txt", require_text=True)
    if not ok_env:
        errors.append(err_env)  # type: ignore[arg-type]
    else:
        try:
            env_data = json.loads(env_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"Invalid JSON in {env_path}: {exc}")
        else:
            if not isinstance(env_data, dict) or not env_data:
                errors.append(f"Expected non-empty JSON object in {env_path}")
            else:
                details.append("repro results/env.txt valid JSON")

    optimal_path = repro_path / "results" / "optimal.csv"
    _, opt_rows, opt_errs = _read_csv(optimal_path, ("scene_id", "c_star"), "repro optimal.csv")
    if opt_errs:
        errors.extend(opt_errs)
    else:
        opt_errors_start = len(errors)
        expected_2d = set(scenes_by_dim[2])
        seen_2d: set[str] = set()
        for idx, row in enumerate(opt_rows, start=2):
            sid = row["scene_id"]
            if sid in seen_2d:
                errors.append(f"{optimal_path}:{idx} duplicate scene_id {sid!r}")
                continue
            seen_2d.add(sid)
            raw_c = (row["c_star"] or "").strip()
            if raw_c != "inf":
                try:
                    c_val = float(raw_c)
                except ValueError:
                    c_val = math.nan
                if not math.isfinite(c_val) or c_val < 0.0:
                    errors.append(f"{optimal_path}:{idx} invalid c_star={row['c_star']!r}")
        missing_2d = sorted(expected_2d - seen_2d)
        if missing_2d:
            errors.append(f"{optimal_path} missing 2D scenes: {', '.join(missing_2d)}")
        elif len(errors) == opt_errors_start:
            details.append(f"repro results/optimal.csv covers all {len(expected_2d)} 2D scenes")

    runs_details, runs_errors = _validate_as11_runs(
        repro_path / "results" / "tables" / "as11_runs.csv",
        scenes_by_dim,
        planners,
        ablation,
        informed,
    )
    details.extend(runs_details)
    errors.extend(runs_errors)

    as11_details, as11_errors = _validate_as11_tables_and_figures(
        repro_path / "results" / "tables",
        repro_path / "results" / "figures",
        scenes_by_dim,
        planners,
        ablation,
    )
    details.extend(as11_details)
    errors.extend(as11_errors)

    return {
        "id": 5,
        "name": "Clean-clone Reproducibility",
        "status": "FAIL" if errors else "PASS",
        "details": details,
        "errors": errors,
    }


def verify_phase1(
    root: Path,
    *,
    run_tests: bool = False,
    build_dir: Path | None = None,
    videos_dir: Path | None = None,
    repro_dir: Path | None = None,
    use_docker_tests: bool = False,
) -> dict[str, Any]:
    """Run all 5 Phase 1 (§I.9) acceptance checks and return structured report."""
    root = Path(root).resolve()
    try:
        scenes_by_dim, planners, ablation, informed = _load_benchmark_spec(root)
    except Exception as exc:
        err_msg = f"Failed to load benchmark matrix from scripts/experiments.py: {exc}"
        criteria = [
            _check_criterion_1(
                root,
                run_tests=run_tests,
                build_dir=build_dir,
                use_docker_tests=use_docker_tests,
            ),
            {"id": 2, "name": "AS13 Dataset & 50 runs/instance", "status": "FAIL", "details": [], "errors": [err_msg]},
            {"id": 3, "name": "AS11 Tables, Figures & p-values", "status": "FAIL", "details": [], "errors": [err_msg]},
            _check_criterion_4(root, videos_dir),
            {
                "id": 5,
                "name": "Clean-clone Reproducibility",
                "status": "SKIP" if repro_dir is None else "FAIL",
                "details": ["Reproducibility check skipped (--repro-dir not provided)"] if repro_dir is None else [],
                "errors": [] if repro_dir is None else [err_msg],
            },
        ]
        return {"criteria": criteria, "overall": "FAIL"}

    criteria = [
        _check_criterion_1(
            root,
            run_tests=run_tests,
            build_dir=build_dir,
            use_docker_tests=use_docker_tests,
        ),
        _check_criterion_2(root, scenes_by_dim, planners, ablation, informed),
        _check_criterion_3(root, scenes_by_dim, planners, ablation),
        _check_criterion_4(root, videos_dir),
        _check_criterion_5(repro_dir, scenes_by_dim, planners, ablation, informed),
    ]
    overall = "FAIL" if any(c["status"] == "FAIL" for c in criteria) else "PASS"
    return {"criteria": criteria, "overall": overall}


def format_summary(report: dict[str, Any]) -> str:
    """Render a concise human-readable §I.9 verification summary table."""
    lines = [
        "Phase 1 (§I.9) Acceptance Verification",
        "=" * 78,
        f"{'ID':<4} {'Criterion':<36} {'Status':<8} Summary",
        "-" * 78,
    ]
    for crit in report["criteria"]:
        summary_msg = crit["errors"][0] if crit["errors"] else (crit["details"][0] if crit["details"] else "")
        lines.append(f"{crit['id']:<4} {crit['name']:<36} {crit['status']:<8} {summary_msg}")
        for extra_detail in (crit["details"] if crit["errors"] else crit["details"][1:]):
            lines.append(f"     INFO:  {extra_detail}")
        for extra_err in crit["errors"][1:]:
            lines.append(f"     ERROR: {extra_err}")
    lines.extend(["-" * 78, f"Overall: {report['overall']}"])
    return "\n".join(lines)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Verify Phase 1 (§I.9) acceptance criteria.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Repository root directory (default: repo containing this script)",
    )
    parser.add_argument(
        "--run-tests",
        action="store_true",
        help="Execute CTest (§I.8) and Python unit test suites",
    )
    parser.add_argument(
        "--use-docker-tests",
        action="store_true",
        help="Run CTest and Python test suites inside 'docker compose run --rm dev'",
    )
    parser.add_argument(
        "--build-dir",
        type=Path,
        default=None,
        help="CMake build directory for CTest (default: <root>/build-docker)",
    )
    parser.add_argument(
        "--videos-dir",
        type=Path,
        default=None,
        help="Directory containing AS12 demo videos/PNGs (default: <root>/results/videos)",
    )
    parser.add_argument(
        "--repro-dir",
        type=Path,
        default=None,
        help="Clean-clone reproducibility output root (optional; SKIP if omitted)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat SKIP as failure (exit 1 unless all 5 criteria PASS)",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="Optional path to write structured JSON verification report",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    report = verify_phase1(
        args.root,
        run_tests=args.run_tests,
        build_dir=args.build_dir,
        videos_dir=args.videos_dir,
        repro_dir=args.repro_dir,
        use_docker_tests=args.use_docker_tests,
    )
    has_fail = any(c["status"] == "FAIL" for c in report["criteria"])
    has_skip = any(c["status"] == "SKIP" for c in report["criteria"])
    failed = has_fail or (args.strict and has_skip)
    report["overall"] = "FAIL" if failed else "PASS"

    print(format_summary(report))
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

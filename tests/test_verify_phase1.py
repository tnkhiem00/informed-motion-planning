"""Unit tests for scripts/verify_phase1.py."""

import csv
import io
import itertools
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import experiments  # noqa: E402
import verify_phase1  # noqa: E402

SCENES = experiments.SCENES
PLANNERS = experiments.PLANNERS
ABLATION = experiments.ABLATION
INFORMED = experiments.INFORMED

AS11_RUNS_HEADER = [
    "experiment", "scene_id", "dim", "planner", "seed", "run_id",
    "budget_ms", "elapsed_ms", "cost", "solved", "first_solution_ms",
    "iter", "clearance", "smoothness", "peak_memory_kb",
    "collision_checks", "nodes_expanded",
]

MW_HEADER = [
    "scene_id", "dim", "family", "metric",
    "configuration_a", "configuration_b", "n_a", "n_b", "u", "p_value",
]


def _write_csv(path: Path, header: list[str], rows: list[list[object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def _populate_as11_results(results_dir: Path) -> None:
    tables = results_dir / "tables"
    figures = results_dir / "figures"
    tables.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)

    run_rows: list[list[object]] = []
    for dim, scenes in SCENES.items():
        budget = 2000 if dim == 2 else 5000
        for scene in scenes:
            for planner in PLANNERS:
                for seed in range(50):
                    run_rows.append([
                        "main", scene, dim, planner, seed, seed,
                        budget, float(budget), 75.0, "True", 1.5,
                        1000, 0.05, 0.2, 20000, 5000, 1000,
                    ])
    for variant in ABLATION:
        exp_name = f"ablation_{variant}"
        for seed in range(50):
            run_rows.append([
                exp_name, "c1_b", 2, INFORMED, seed, seed,
                2000, 2000.0, 71.0, "True", 0.5,
                1000, 0.05, 0.2, 18000, 4000, 900,
            ])
    _write_csv(tables / "as11_runs.csv", AS11_RUNS_HEADER, run_rows)

    _write_csv(
        tables / "as11_summary.csv",
        ["experiment", "scene_id", "dim", "planner", "runs", "solved", "success_rate"],
        [["main", "c1_a", 2, "rrt_star", 50, 50, 1.0]],
    )
    _write_csv(
        tables / "as11_optimality_gap.csv",
        ["experiment", "scene_id", "dim", "planner", "time_ms", "c_star", "runs", "gap_median"],
        [["main", "c1_a", 2, "rrt_star", 2000, 70.0, 50, 0.01]],
    )
    _write_csv(
        tables / "as11_time_series.csv",
        ["experiment", "scene_id", "dim", "planner", "time_ms", "runs", "c_star", "success_rate"],
        [["main", "c1_a", 2, "rrt_star", 20, 50, 70.0, 1.0]],
    )

    mw_rows: list[list[object]] = []
    for dim, scenes in SCENES.items():
        for scene in scenes:
            for cfg_a, cfg_b in itertools.combinations(sorted(PLANNERS), 2):
                for metric in ("cost", "first_solution_ms"):
                    mw_rows.append([scene, dim, "main", metric, cfg_a, cfg_b, 50, 50, 1250, 0.5])
    ablation_cfgs = sorted(f"ablation_{v}" for v in ABLATION)
    for cfg_a, cfg_b in itertools.combinations(ablation_cfgs, 2):
        for metric in ("cost", "first_solution_ms"):
            mw_rows.append(["c1_b", 2, "ablation", metric, cfg_a, cfg_b, 50, 50, 1250, 0.25])
    _write_csv(tables / "as11_mann_whitney.csv", MW_HEADER, mw_rows)

    tex_stub = "\\begin{tabular}{ll}\n\\hline\na & b \\\\\n\\hline\n\\end{tabular}\n"
    for stem in ("as11_summary", "as11_mann_whitney", "as11_optimality_gap"):
        (tables / f"{stem}.tex").write_text(tex_stub, encoding="utf-8")

    pdf_stub = b"%PDF-1.4\n1 0 obj <<>> endobj\n%%EOF\n"
    for dim, scenes in SCENES.items():
        for scene in scenes:
            (figures / f"{scene}_cost_time.pdf").write_bytes(pdf_stub)
            (figures / f"{scene}_success_time.pdf").write_bytes(pdf_stub)
            if dim == 2:
                (figures / f"{scene}_gap.pdf").write_bytes(pdf_stub)
    (figures / "runtime_loglog.pdf").write_bytes(pdf_stub)
    (figures / "c1_b_ablation.pdf").write_bytes(pdf_stub)


def _build_complete_fixture(base_dir: Path) -> tuple[Path, Path, Path]:
    root = base_dir / "repo"
    videos_dir = root / "results" / "videos"
    repro_dir = base_dir / "repro"

    (root / "scripts").mkdir(parents=True, exist_ok=True)
    shutil.copy2(SCRIPTS_DIR / "as14_selected.py", root / "scripts" / "as14_selected.py")
    shutil.copy2(SCRIPTS_DIR / "experiments.py", root / "scripts" / "experiments.py")
    (root / "scripts" / "make_demo_videos.sh").write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
    (root / "analysis").mkdir(parents=True, exist_ok=True)
    (root / "analysis" / "animate.py").write_text('"""animate stub"""\n', encoding="utf-8")

    # AS14 tables
    tables = root / "results" / "tables"
    _write_csv(
        tables / "as14_tuning.csv",
        ["stage", "eta", "gamma_factor", "goal_bias", "time_ms", "planner", "scene_id"],
        [["bias", 2, 1.1, 0.2, 2000, "informed_rrt_star", "c1_a_tune"]],
    )
    _write_csv(
        tables / "as14_summary.csv",
        ["stage", "eta", "gamma_factor", "goal_bias", "time_ms", "planner", "class", "dim"],
        [["bias", 2, 1.1, 0.2, 2000, "informed_rrt_star", "C1", 2]],
    )
    _write_csv(
        tables / "as14_scene_summary.csv",
        ["stage", "eta", "gamma_factor", "goal_bias", "time_ms", "planner", "scene_id"],
        [["bias", 2, 1.1, 0.2, 2000, "informed_rrt_star", "c1_a_tune"]],
    )

    # AS13 SHA256SUMS + AS11 outputs
    datasets_dir = root / "results" / "datasets"
    datasets_dir.mkdir(parents=True, exist_ok=True)
    (datasets_dir / "SHA256SUMS").write_text(
        f"{'a' * 64}  as13-official-data-ff25a8e.tar.gz\n", encoding="utf-8"
    )
    _populate_as11_results(root / "results")

    # AS12 videos
    videos_dir.mkdir(parents=True, exist_ok=True)
    for name in (
        "c1_a_informed_seed7.mp4",
        "c1_a_informed_seed7.png",
        "c2_w06_informed_seed7.mp4",
        "c2_w06_informed_seed7.png",
    ):
        (videos_dir / name).write_bytes(b"DEMO_BYTES")

    # AS15 profiling
    prof_root = root / "results" / "profiling"
    prof_root.mkdir(parents=True, exist_ok=True)
    (prof_root / "README.md").write_text("# Profiling Summary\n", encoding="utf-8")
    for scene_id, dim in (("c1_b", 2), ("c2_w02", 2), ("c3_4d_a", 4)):
        sub = prof_root / f"{scene_id}_informed_rrt_star_seed0"
        sub.mkdir(parents=True, exist_ok=True)
        (sub / "perf.data").write_bytes(b"PERFDATA" * 32)
        (sub / "perf_report.txt").write_text("# Overhead\n  40.0%  imp::CollisionChecker\n", encoding="utf-8")
        meta = {
            "command": ["./build-profile/imp_bench", "--planner", "informed_rrt_star", "--scene", f"scenes/test/{scene_id}.scene"],
            "planner": "informed_rrt_star",
            "scene": f"scenes/test/{scene_id}.scene",
            "scene_id": scene_id,
            "dim": dim,
            "seed": 0,
            "build_type": "Release",
            "time_ms": 10000,
            "perf_event": "cpu-clock",
        }
        (sub / "metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    # Clean-clone repro directory
    repro_raw = repro_dir / "results" / "raw"
    repro_raw.mkdir(parents=True, exist_ok=True)
    manifest_runs = []
    for dim, scenes in SCENES.items():
        for scene in scenes:
            for planner in PLANNERS:
                for seed in range(50):
                    manifest_runs.append({
                        "experiment": "main",
                        "scene_id": scene,
                        "dim": dim,
                        "planner": planner,
                        "seed": seed,
                        "csv": f"main/{planner}/{scene}_{seed}.csv",
                        "meta": f"main/{planner}/{scene}_{seed}.meta",
                    })
    for variant in ABLATION:
        exp_name = f"ablation_{variant}"
        for seed in range(50):
            manifest_runs.append({
                "experiment": exp_name,
                "scene_id": "c1_b",
                "dim": 2,
                "planner": INFORMED,
                "seed": seed,
                "csv": f"{exp_name}/{INFORMED}/c1_b_{seed}.csv",
                "meta": f"{exp_name}/{INFORMED}/c1_b_{seed}.meta",
            })
    (repro_raw / "as13_manifest.json").write_text(
        json.dumps({"schema_version": 1, "mode": "full", "runs": manifest_runs}),
        encoding="utf-8",
    )
    (repro_dir / "results" / "env.txt").write_text(
        json.dumps({"provenance": {"source": {"commit": "abc1234"}}, "python": "3.10.12"}),
        encoding="utf-8",
    )
    _write_csv(
        repro_dir / "results" / "optimal.csv",
        ["scene_id", "c_star"],
        [[scene, 70.5] for scene in SCENES[2]],
    )
    _populate_as11_results(repro_dir / "results")

    return root, videos_dir, repro_dir


class VerifyPhase1Test(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base_dir = Path(self.tmp.name)
        self.root, self.videos_dir, self.repro_dir = _build_complete_fixture(self.base_dir)

    def _run_cli(self, args: list[str]) -> tuple[int, str]:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = verify_phase1.main(args)
        return rc, buf.getvalue()

    def test_all_criteria_pass_on_complete_fixture(self) -> None:
        json_out = self.base_dir / "verify.json"
        rc, output = self._run_cli([
            "--root", str(self.root),
            "--videos-dir", str(self.videos_dir),
            "--repro-dir", str(self.repro_dir),
            "--strict",
            "--json-out", str(json_out),
        ])
        self.assertEqual(rc, 0, msg=output)
        self.assertTrue(json_out.is_file())
        data = json.loads(json_out.read_text(encoding="utf-8"))
        self.assertEqual(data["overall"], "PASS")
        self.assertEqual(len(data["criteria"]), 5)
        self.assertEqual([c["id"] for c in data["criteria"]], [1, 2, 3, 4, 5])
        for crit in data["criteria"]:
            self.assertEqual(crit["status"], "PASS", msg=crit)
            self.assertEqual(crit["errors"], [])

        # Also works as standalone CLI script with default videos_dir=<root>/results/videos
        proc = subprocess.run(
            [
                sys.executable, "-B", str(SCRIPTS_DIR / "verify_phase1.py"),
                "--root", str(self.root),
                "--repro-dir", str(self.repro_dir),
                "--strict",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)

    def test_fails_when_figure_pdf_missing(self) -> None:
        (self.root / "results" / "figures" / "c2_w02_gap.pdf").unlink()
        rc, output = self._run_cli([
            "--root", str(self.root),
            "--videos-dir", str(self.videos_dir),
            "--repro-dir", str(self.repro_dir),
        ])
        self.assertEqual(rc, 1, msg=output)
        res = verify_phase1.verify_phase1(
            self.root, videos_dir=self.videos_dir, repro_dir=self.repro_dir
        )
        self.assertEqual(res["overall"], "FAIL")
        crit3 = next(c for c in res["criteria"] if c["id"] == 3)
        self.assertEqual(crit3["status"], "FAIL")

    def test_fails_when_as11_runs_missing_a_run(self) -> None:
        runs_csv = self.root / "results" / "tables" / "as11_runs.csv"
        lines = runs_csv.read_text(encoding="utf-8").splitlines(keepends=True)
        self.assertEqual(len(lines), 2151)
        runs_csv.write_text("".join(lines[:-1]), encoding="utf-8")

        rc, output = self._run_cli([
            "--root", str(self.root),
            "--videos-dir", str(self.videos_dir),
            "--repro-dir", str(self.repro_dir),
        ])
        self.assertEqual(rc, 1, msg=output)
        res = verify_phase1.verify_phase1(
            self.root, videos_dir=self.videos_dir, repro_dir=self.repro_dir
        )
        crit2 = next(c for c in res["criteria"] if c["id"] == 2)
        self.assertEqual(crit2["status"], "FAIL")

    def test_fails_when_mann_whitney_has_invalid_pvalue(self) -> None:
        mw_csv = self.root / "results" / "tables" / "as11_mann_whitney.csv"
        original = mw_csv.read_text(encoding="utf-8")
        for bad_val in ("NaN", "", "-0.1", "1.5"):
            with self.subTest(bad_val=bad_val):
                rows = list(csv.reader(io.StringIO(original)))
                rows[1][-1] = bad_val
                _write_csv(mw_csv, rows[0], rows[1:])
                res = verify_phase1.verify_phase1(
                    self.root, videos_dir=self.videos_dir, repro_dir=self.repro_dir
                )
                crit3 = next(c for c in res["criteria"] if c["id"] == 3)
                self.assertEqual(crit3["status"], "FAIL")
                self.assertEqual(res["overall"], "FAIL")

        # Also fail if a main or ablation planner pair row is dropped
        for drop_idx in (1, -1):
            with self.subTest(drop_idx=drop_idx):
                rows = list(csv.reader(io.StringIO(original)))
                header, body = rows[0], rows[1:]
                del body[0 if drop_idx == 1 else -1]
                _write_csv(mw_csv, header, body)
                res = verify_phase1.verify_phase1(
                    self.root, videos_dir=self.videos_dir, repro_dir=self.repro_dir
                )
                crit3 = next(c for c in res["criteria"] if c["id"] == 3)
                self.assertEqual(crit3["status"], "FAIL")

    def test_fails_when_profiling_metadata_missing_required_key(self) -> None:
        meta_path = (
            self.root / "results" / "profiling" / "c3_4d_a_informed_rrt_star_seed0" / "metadata.json"
        )
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        del meta["build_type"]
        meta_path.write_text(json.dumps(meta), encoding="utf-8")

        rc, output = self._run_cli([
            "--root", str(self.root),
            "--videos-dir", str(self.videos_dir),
            "--repro-dir", str(self.repro_dir),
        ])
        self.assertEqual(rc, 1, msg=output)
        res = verify_phase1.verify_phase1(
            self.root, videos_dir=self.videos_dir, repro_dir=self.repro_dir
        )
        crit4 = next(c for c in res["criteria"] if c["id"] == 4)
        self.assertEqual(crit4["status"], "FAIL")

    def test_fails_when_c2_animation_missing(self) -> None:
        (self.videos_dir / "c2_w06_informed_seed7.mp4").unlink()
        rc, output = self._run_cli([
            "--root", str(self.root),
            "--videos-dir", str(self.videos_dir),
            "--repro-dir", str(self.repro_dir),
        ])
        self.assertEqual(rc, 1, msg=output)
        res = verify_phase1.verify_phase1(
            self.root, videos_dir=self.videos_dir, repro_dir=self.repro_dir
        )
        crit4 = next(c for c in res["criteria"] if c["id"] == 4)
        self.assertEqual(crit4["status"], "FAIL")

    def test_repro_dir_skip_vs_strict_and_incomplete_manifest_fail(self) -> None:
        # Omitted --repro-dir -> SKIP, exit 0 without --strict
        rc_non_strict, out_non_strict = self._run_cli([
            "--root", str(self.root),
            "--videos-dir", str(self.videos_dir),
        ])
        self.assertEqual(rc_non_strict, 0, msg=out_non_strict)
        res_skip = verify_phase1.verify_phase1(self.root, videos_dir=self.videos_dir)
        crit5 = next(c for c in res_skip["criteria"] if c["id"] == 5)
        self.assertEqual(crit5["status"], "SKIP")
        self.assertEqual(res_skip["overall"], "PASS")

        # Omitted --repro-dir with --strict -> exit 1
        json_strict = self.base_dir / "strict_skip.json"
        rc_strict, out_strict = self._run_cli([
            "--root", str(self.root),
            "--videos-dir", str(self.videos_dir),
            "--strict",
            "--json-out", str(json_strict),
        ])
        self.assertEqual(rc_strict, 1, msg=out_strict)
        strict_data = json.loads(json_strict.read_text(encoding="utf-8"))
        self.assertEqual(strict_data["overall"], "FAIL")

        # Incomplete manifest (2149 entries) -> FAIL even without --strict
        manifest_path = self.repro_dir / "results" / "raw" / "as13_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["runs"] = manifest["runs"][:-1]
        self.assertEqual(len(manifest["runs"]), 2149)
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

        rc_bad_manifest, out_bad_manifest = self._run_cli([
            "--root", str(self.root),
            "--videos-dir", str(self.videos_dir),
            "--repro-dir", str(self.repro_dir),
        ])
        self.assertEqual(rc_bad_manifest, 1, msg=out_bad_manifest)
        res_bad = verify_phase1.verify_phase1(
            self.root, videos_dir=self.videos_dir, repro_dir=self.repro_dir
        )
        crit5_bad = next(c for c in res_bad["criteria"] if c["id"] == 5)
        self.assertEqual(crit5_bad["status"], "FAIL")
        self.assertEqual(res_bad["overall"], "FAIL")

    def test_fails_when_perf_data_exceeds_10_mib(self) -> None:
        perf_file = (
            self.root / "results" / "profiling" / "c1_b_informed_rrt_star_seed0" / "perf.data"
        )
        perf_file.write_bytes(b"x" * (10 * 1024 * 1024 + 1))
        res = verify_phase1.verify_phase1(
            self.root, videos_dir=self.videos_dir, repro_dir=self.repro_dir
        )
        crit4 = next(c for c in res["criteria"] if c["id"] == 4)
        self.assertEqual(crit4["status"], "FAIL")

    def test_run_tests_checks_ctest_suites_and_docker_flag(self) -> None:
        (self.root / "build-docker").mkdir(parents=True, exist_ok=True)
        for rel in (
            "tests/test_tune_as14.py",
            "tests/test_run_experiments.py",
            "tests/test_as13_workflow.py",
            "tests/test_profile.py",
            "tests/test_verify_phase1.py",
        ):
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text("import unittest\n", encoding="utf-8")
        (self.root / "analysis" / "tests").mkdir(parents=True, exist_ok=True)

        real_ctest_n = (
            "  Test  #1: KdTreeBrute/std::integral_constant<int, 2>.MatchesBruteForce\n"
            "  Test #10: Collision.NarrowPassage\n"
            "  Test #20: SamplerTest/0.Uniform\n"
            "  Test #30: TreeDeep.ChangeParentNoStackOverflow\n"
            "  Test #40: RRTStar.FindsValidPathThroughNarrowCorridor\n"
        )
        recorded_cmds: list[list[str]] = []

        def fake_run(cmd, **kwargs):
            recorded_cmds.append(list(cmd))
            if "-N" in cmd:
                return subprocess.CompletedProcess(cmd, 0, stdout=real_ctest_n, stderr="")
            return subprocess.CompletedProcess(cmd, 0, stdout="OK\n", stderr="")

        with patch.object(verify_phase1.subprocess, "run", side_effect=fake_run):
            res = verify_phase1.verify_phase1(
                self.root,
                run_tests=True,
                build_dir=Path("build-docker"),
                videos_dir=self.videos_dir,
                repro_dir=self.repro_dir,
                use_docker_tests=True,
            )
        crit1 = next(c for c in res["criteria"] if c["id"] == 1)
        self.assertEqual(crit1["status"], "PASS", msg=crit1)
        self.assertTrue(all(cmd[:4] == ["docker", "compose", "run", "--rm"] for cmd in recorded_cmds))

        # Missing RRTStar suite in ctest -N must fail Criterion 1
        missing_suite_ctest_n = real_ctest_n.replace("RRTStar", "OtherSuite")

        def fake_run_missing_suite(cmd, **kwargs):
            if "-N" in cmd:
                return subprocess.CompletedProcess(cmd, 0, stdout=missing_suite_ctest_n, stderr="")
            return subprocess.CompletedProcess(cmd, 0, stdout="OK\n", stderr="")

        with patch.object(verify_phase1.subprocess, "run", side_effect=fake_run_missing_suite):
            res_missing = verify_phase1.verify_phase1(
                self.root,
                run_tests=True,
                build_dir=self.root / "build-docker",
                videos_dir=self.videos_dir,
                repro_dir=self.repro_dir,
                use_docker_tests=False,
            )
        crit1_missing = next(c for c in res_missing["criteria"] if c["id"] == 1)
        self.assertEqual(crit1_missing["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()

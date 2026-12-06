"""Unit tests for scripts/profile.sh."""

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE_SH = ROOT / "scripts" / "profile.sh"
sys.path.insert(0, str(ROOT / "scripts"))
import as14_selected  # noqa: E402


FAKE_BENCH_CODE = r"""#!/usr/bin/env python3
import os
import sys
from pathlib import Path


def parse_dim(scene_path: Path) -> int:
    for line in scene_path.read_text(encoding="utf-8").splitlines():
        tokens = line.partition("#")[0].split()
        if tokens and tokens[0] == "dim":
            return int(tokens[1])
    raise ValueError(f"missing dim in {scene_path}")


def main() -> int:
    argv = sys.argv[1:]
    log_path = os.environ.get("FAKE_BENCH_ARGV_LOG")
    if log_path:
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write(repr(argv) + "\n")

    args = {}
    no_rewire = False
    i = 0
    while i < len(argv):
        flag = argv[i]
        if flag == "--no-rewire":
            no_rewire = True
            i += 1
        elif flag.startswith("--"):
            if i + 1 >= len(argv):
                print(f"missing value for {flag}", file=sys.stderr)
                return 2
            args[flag] = argv[i + 1]
            i += 2
        else:
            print(f"unexpected arg {flag}", file=sys.stderr)
            return 2

    planner = args["--planner"]
    if planner == "ompl_rrtconnect":
        if no_rewire or "--gamma-factor" in args or "--goal-bias" in args:
            print("RRT* flags not allowed for ompl_rrtconnect", file=sys.stderr)
            return 2

    scene_path = Path(args["--scene"])
    dim = parse_dim(scene_path)
    scene_id = scene_path.stem
    seed = args["--seed"]
    run_id = args["--run-id"]
    out_csv = Path(args["--out"])
    if out_csv.suffix != ".csv":
        print("expected .csv output", file=sys.stderr)
        return 2
    if out_csv.exists():
        print(f"output already exists: {out_csv}", file=sys.stderr)
        return 1

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    header = (
        "planner,scene_id,dim,seed,run_id,iter,elapsed_ms,best_cost,"
        "clearance,smoothness,collision_checks,nodes_expanded,peak_memory_kb\n"
    )
    if planner == "ompl_rrtconnect":
        time_ms = float(args["--time-ms"])
        # imp_bench emits the measured completion row early and pads replay rows up to --time-ms
        row1 = f"{planner},{scene_id},{dim},{seed},{run_id},,14.5,104.75,2.5,0.12,500,25,6420\n"
        row2 = f"{planner},{scene_id},{dim},{seed},{run_id},,{time_ms:.1f},104.75,2.5,0.12,,,\n"
    else:
        row1 = f"{planner},{scene_id},{dim},{seed},{run_id},10,20.0,125.5,1.5,0.2,500,25,\n"
        row2 = f"{planner},{scene_id},{dim},{seed},{run_id},420,501.25,104.75,2.5,0.12,18500,421,6420\n"
    out_csv.write_text(header + row1 + row2, encoding="utf-8")
    out_csv.with_suffix(".meta").write_text(f"planner={planner}\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
"""


FAKE_PERF_CODE = r"""#!/usr/bin/env python3
import os
import subprocess
import sys
from pathlib import Path


def main() -> int:
    argv = sys.argv[1:]
    if os.environ.get("FAKE_PERF_BROKEN") == "1":
        print(
            "WARNING: perf not found for kernel 6.6.87.2-microsoft-standard-WSL2",
            file=sys.stderr,
        )
        return 2

    if argv == ["--version"]:
        print("perf version 5.15.167")
        return 0

    if not argv:
        return 2

    subcmd = argv[0]
    if subcmd == "record":
        if "--" not in argv:
            print("perf record missing -- separator", file=sys.stderr)
            return 2
        sep = argv.index("--")
        opts = argv[1:sep]
        cmd = argv[sep + 1 :]
        out_path = None
        event = ""
        freq = ""
        call_graph = ""
        i = 0
        while i < len(opts):
            if opts[i] == "-o":
                out_path = Path(opts[i + 1])
                i += 2
            elif opts[i] == "-e":
                event = opts[i + 1]
                i += 2
            elif opts[i] == "-F":
                freq = opts[i + 1]
                i += 2
            elif opts[i] == "--call-graph":
                call_graph = opts[i + 1]
                i += 2
            else:
                i += 1

        if os.environ.get("FAKE_PERF_PERM_DENIED") == "1":
            if out_path is not None:
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_bytes(b"")
            print(
                "Error:\n"
                "Access to performance monitoring and observability operations is limited.\n"
                "Consider adjusting /proc/sys/kernel/perf_event_paranoid setting.\n",
                file=sys.stderr,
            )
            return 255

        fail_events = {
            e.strip()
            for e in os.environ.get("FAKE_PERF_FAIL_EVENTS", "").split(",")
            if e.strip()
        }
        if event in fail_events:
            print(f"Error: event '{event}' is not supported.", file=sys.stderr)
            return 255

        downgrade_map = {}
        for item in os.environ.get("FAKE_PERF_DOWNGRADE_MAP", "").split(","):
            if ":" in item:
                src, dst = item.split(":", 1)
                downgrade_map[src.strip()] = dst.strip()
        recorded_event = downgrade_map.get(event, event)

        if cmd:
            rc = subprocess.run(cmd, check=False).returncode
            if rc != 0:
                return rc

        if out_path is not None:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(
                f"FAKE_PERF_DATA event={recorded_event} freq={freq} cg={call_graph}\n".encode("utf-8")
            )
        return 0

    if subcmd == "evlist":
        if os.environ.get("FAKE_PERF_DISABLE_EVLIST") == "1":
            print("unknown perf subcommand: evlist", file=sys.stderr)
            return 2
        in_path = None
        for i, tok in enumerate(argv):
            if tok == "-i" and i + 1 < len(argv):
                in_path = Path(argv[i + 1])
        if in_path is None or not in_path.is_file() or in_path.stat().st_size == 0:
            print("perf evlist: missing or empty perf.data", file=sys.stderr)
            return 1
        raw = in_path.read_text(encoding="utf-8", errors="replace")
        for tok in raw.split():
            if tok.startswith("event="):
                print(tok.split("=", 1)[1])
                return 0
        return 0

    if subcmd == "report":
        in_path = None
        no_children = "--no-children" in argv
        for i, tok in enumerate(argv):
            if tok == "-i" and i + 1 < len(argv):
                in_path = Path(argv[i + 1])
        if in_path is None or not in_path.is_file() or in_path.stat().st_size == 0:
            print("perf report: missing or empty perf.data", file=sys.stderr)
            return 1
        if no_children:
            print("# Flat self-time profile (--no-children)")
            print("  42.10%  imp_bench  imp_bench  [.] imp::CollisionChecker<2>::segmentFree")
            print("  28.50%  imp_bench  imp_bench  [.] imp::KdTree<2>::near")
        else:
            print("# Call-graph profile (Children)")
            print("  85.00%   5.00%  imp_bench  imp_bench  [.] imp::RRTStar<2>::plan")
            print("  42.10%  42.10%  imp_bench  imp_bench  [.] imp::CollisionChecker<2>::segmentFree")
        return 0

    print(f"unknown perf subcommand: {subcmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
"""


def make_executable(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


class ProfileScriptTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.tmp_path = Path(self.tmp.name)
        self.fake_bench = make_executable(self.tmp_path / "fake_imp_bench", FAKE_BENCH_CODE)
        self.fake_perf = make_executable(self.tmp_path / "fake_perf", FAKE_PERF_CODE)

    def run_profile(self, args, env_overrides=None):
        env = os.environ.copy()
        env.pop("PERF_BIN", None)
        env.pop("PERF_SEARCH_GLOB", None)
        env.pop("PERF_EVENT", None)
        env.pop("PERF_FREQ", None)
        env.pop("PERF_CALL_GRAPH", None)
        if env_overrides:
            env.update(env_overrides)
        return subprocess.run(
            ["bash", str(PROFILE_SH), *args],
            cwd=ROOT,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_rejects_missing_required_args_and_invalid_planner_or_scene(self):
        cases = [
            (
                "missing_out_dir",
                [
                    "--planner", "informed_rrt_star",
                    "--scene", "scenes/test/c1_b.scene",
                    "--seed", "0",
                    "--time-ms", "500",
                    "--binary", str(self.fake_bench),
                    "--skip-build",
                ],
                "--out-dir",
            ),
            (
                "invalid_planner",
                [
                    "--planner", "foo",
                    "--scene", "scenes/test/c1_b.scene",
                    "--seed", "0",
                    "--time-ms", "500",
                    "--out-dir", str(self.tmp_path / "bad_planner"),
                    "--binary", str(self.fake_bench),
                    "--skip-build",
                ],
                "planner",
            ),
            (
                "missing_scene_flag",
                [
                    "--planner", "informed_rrt_star",
                    "--seed", "0",
                    "--time-ms", "500",
                    "--out-dir", str(self.tmp_path / "no_scene"),
                    "--binary", str(self.fake_bench),
                    "--skip-build",
                ],
                "--scene",
            ),
            (
                "nonexistent_scene",
                [
                    "--planner", "informed_rrt_star",
                    "--scene", str(self.tmp_path / "does_not_exist.scene"),
                    "--seed", "0",
                    "--time-ms", "500",
                    "--out-dir", str(self.tmp_path / "missing_scene"),
                    "--binary", str(self.fake_bench),
                    "--skip-build",
                ],
                "scene",
            ),
        ]
        for label, args, expected_err in cases:
            with self.subTest(case=label):
                proc = self.run_profile(args, {"PERF_BIN": str(self.fake_perf)})
                self.assertNotEqual(proc.returncode, 0, f"expected failure for {label}")
                self.assertIn(expected_err, proc.stderr.lower(), f"unexpected stderr for {label}: {proc.stderr}")

    def test_single_run_writes_perf_data_report_and_metadata_with_as14_defaults(self):
        out_dir = self.tmp_path / "out"
        argv_log = self.tmp_path / "bench_argv.log"
        proc = self.run_profile(
            [
                "--planner", "informed_rrt_star",
                "--scene", "scenes/test/c1_b.scene",
                "--seed", "0",
                "--time-ms", "500",
                "--out-dir", str(out_dir),
                "--binary", str(self.fake_bench),
                "--skip-build",
            ],
            {
                "PERF_BIN": str(self.fake_perf),
                "FAKE_BENCH_ARGV_LOG": str(argv_log),
            },
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)

        perf_data = out_dir / "perf.data"
        perf_report = out_dir / "perf_report.txt"
        metadata_path = out_dir / "metadata.json"
        self.assertTrue(perf_data.is_file())
        self.assertGreater(perf_data.stat().st_size, 0)
        self.assertTrue(perf_report.is_file())
        self.assertTrue(metadata_path.is_file())
        self.assertEqual(
            {p.name for p in out_dir.iterdir()},
            {"perf.data", "perf_report.txt", "metadata.json"},
        )

        report_text = perf_report.read_text(encoding="utf-8")
        self.assertIn("--no-children", report_text)
        self.assertIn("Flat Profile", report_text)
        self.assertIn("Call-Graph Profile", report_text)
        self.assertIn("imp::CollisionChecker<2>::segmentFree", report_text)
        self.assertIn("imp::RRTStar<2>::plan", report_text)

        meta = json.loads(metadata_path.read_text(encoding="utf-8"))
        required_keys = {
            "command", "perf_command", "planner", "scene", "scene_id", "dim",
            "seed", "time_ms", "planner_options", "build_type", "cxx_flags",
            "binary", "binary_sha256", "git_commit", "perf_binary", "perf_version",
            "perf_event", "perf_freq", "perf_call_graph", "kernel", "cpu_model",
            "timestamp_utc", "perf_data_bytes", "run_csv_summary",
        }
        self.assertTrue(required_keys.issubset(meta.keys()), msg=required_keys - meta.keys())
        self.assertEqual(meta["planner"], "informed_rrt_star")
        self.assertEqual(meta["scene"], "scenes/test/c1_b.scene")
        self.assertEqual(meta["scene_id"], "c1_b")
        self.assertEqual(meta["dim"], 2)
        self.assertEqual(meta["seed"], 0)
        self.assertEqual(meta["time_ms"], 500)
        self.assertEqual(meta["build_type"], "Release")
        for flag in ("-O3", "-DNDEBUG", "-g", "-fno-omit-frame-pointer"):
            self.assertIn(flag, meta["cxx_flags"])
        self.assertEqual(len(meta["binary_sha256"]), 64)
        self.assertEqual(meta["perf_data_bytes"], perf_data.stat().st_size)
        self.assertEqual(meta["perf_binary"], str(self.fake_perf))
        self.assertEqual(meta["perf_freq"], 999)
        self.assertEqual(meta["perf_call_graph"], "fp")

        opts = meta["planner_options"]
        for k, v in as14_selected.RRT_STAR_OPTIONS.items():
            self.assertEqual(opts[k], v)
        self.assertEqual(opts["clearance_step"], 0.2)

        summary = meta["run_csv_summary"]
        self.assertEqual(
            summary,
            {
                "iter": 420,
                "elapsed_ms": 501.25,
                "best_cost": 104.75,
                "collision_checks": 18500,
                "nodes_expanded": 421,
                "peak_memory_kb": 6420,
            },
        )

        logged_lines = argv_log.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(logged_lines), 1)
        self.assertIn("--gamma-factor", logged_lines[0])
        self.assertIn("--goal-bias", logged_lines[0])
        self.assertNotIn("--no-rewire", logged_lines[0])

    def test_suite_mode_runs_c1_c2_c3(self):
        prof_root = self.tmp_path / "prof"
        proc = self.run_profile(
            [
                "--suite",
                "--out-dir", str(prof_root),
                "--seed", "0",
                "--time-ms", "500",
                "--binary", str(self.fake_bench),
                "--skip-build",
            ],
            {"PERF_BIN": str(self.fake_perf)},
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)

        expected = [
            ("c1_b_informed_rrt_star_seed0", "c1_b", 2),
            ("c2_w02_informed_rrt_star_seed0", "c2_w02", 2),
            ("c3_4d_a_informed_rrt_star_seed0", "c3_4d_a", 4),
        ]
        for subdir, scene_id, dim in expected:
            d = prof_root / subdir
            self.assertTrue((d / "perf.data").is_file(), f"missing perf.data in {d}")
            self.assertGreater((d / "perf.data").stat().st_size, 0)
            self.assertTrue((d / "perf_report.txt").is_file(), f"missing perf_report.txt in {d}")
            self.assertTrue((d / "metadata.json").is_file(), f"missing metadata.json in {d}")
            meta = json.loads((d / "metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["scene_id"], scene_id)
            self.assertEqual(meta["dim"], dim)
            self.assertEqual(meta["planner"], "informed_rrt_star")
            self.assertEqual(meta["seed"], 0)
            self.assertEqual(meta["time_ms"], 500)

    def test_event_auto_falls_back_from_cycles_to_cpu_clock(self):
        out_dir = self.tmp_path / "fallback_out"
        proc = self.run_profile(
            [
                "--planner", "informed_rrt_star",
                "--scene", "scenes/test/c1_b.scene",
                "--seed", "0",
                "--time-ms", "500",
                "--out-dir", str(out_dir),
                "--binary", str(self.fake_bench),
                "--skip-build",
            ],
            {
                "PERF_BIN": str(self.fake_perf),
                "FAKE_PERF_FAIL_EVENTS": "cycles",
            },
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        meta = json.loads((out_dir / "metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["perf_event"], "cpu-clock")

    def test_event_auto_detects_silent_cycles_downgrade_via_evlist(self):
        out_dir = self.tmp_path / "downgrade_out"
        proc = self.run_profile(
            [
                "--planner", "informed_rrt_star",
                "--scene", "scenes/test/c1_b.scene",
                "--seed", "0",
                "--time-ms", "500",
                "--out-dir", str(out_dir),
                "--binary", str(self.fake_bench),
                "--skip-build",
            ],
            {
                "PERF_BIN": str(self.fake_perf),
                "FAKE_PERF_DOWNGRADE_MAP": "cycles:cpu-clock",
            },
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        meta = json.loads((out_dir / "metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["perf_event"], "cpu-clock")

    def test_event_auto_succeeds_when_evlist_unsupported(self):
        out_dir = self.tmp_path / "no_evlist_out"
        proc = self.run_profile(
            [
                "--planner", "informed_rrt_star",
                "--scene", "scenes/test/c1_b.scene",
                "--seed", "0",
                "--time-ms", "500",
                "--out-dir", str(out_dir),
                "--binary", str(self.fake_bench),
                "--skip-build",
            ],
            {
                "PERF_BIN": str(self.fake_perf),
                "FAKE_PERF_DISABLE_EVLIST": "1",
            },
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        meta = json.loads((out_dir / "metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["perf_event"], "cycles")

    def test_resolves_linux_tools_perf_when_path_perf_fails(self):
        broken_dir = self.tmp_path / "broken_bin"
        broken_perf = make_executable(
            broken_dir / "perf",
            "#!/usr/bin/env python3\nimport sys\nprint('WARNING: perf not found for kernel', file=sys.stderr)\nsys.exit(2)\n",
        )
        self.assertTrue(broken_perf.exists())

        older_perf = make_executable(self.tmp_path / "linux-tools-5.15.0-91" / "perf", FAKE_PERF_CODE)
        newest_perf = make_executable(self.tmp_path / "linux-tools-5.15.0-100" / "perf", FAKE_PERF_CODE)
        self.assertTrue(older_perf.exists())

        out_dir = self.tmp_path / "linux_tools_out"
        proc = self.run_profile(
            [
                "--planner", "informed_rrt_star",
                "--scene", "scenes/test/c1_b.scene",
                "--seed", "0",
                "--time-ms", "500",
                "--out-dir", str(out_dir),
                "--binary", str(self.fake_bench),
                "--skip-build",
            ],
            {
                "PATH": f"{broken_dir}:{os.environ['PATH']}",
                "PERF_SEARCH_GLOB": str(self.tmp_path / "linux-tools-*" / "perf"),
            },
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        meta = json.loads((out_dir / "metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["perf_binary"], str(newest_perf))

    def test_reports_actionable_error_on_perf_permission_denied(self):
        for event in ("auto", "cpu-clock"):
            with self.subTest(event=event):
                out_dir = self.tmp_path / f"perm_{event}"
                proc = self.run_profile(
                    [
                        "--planner", "informed_rrt_star",
                        "--scene", "scenes/test/c1_b.scene",
                        "--seed", "0",
                        "--time-ms", "500",
                        "--event", event,
                        "--out-dir", str(out_dir),
                        "--binary", str(self.fake_bench),
                        "--skip-build",
                    ],
                    {
                        "PERF_BIN": str(self.fake_perf),
                        "FAKE_PERF_PERM_DENIED": "1",
                    },
                )
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn("perf_event_paranoid", proc.stderr)
                self.assertFalse((out_dir / "perf.data").exists())

    def test_handles_spaces_in_out_dir_and_overwrites_stale_data(self):
        out_dir = self.tmp_path / "out dir"
        out_dir.mkdir(parents=True)
        (out_dir / "perf.data").write_bytes(b"STALE")
        (out_dir / "perf_report.txt").write_text("STALE_REPORT", encoding="utf-8")
        (out_dir / "metadata.json").write_text("STALE_META", encoding="utf-8")

        spaced_bench = make_executable(self.tmp_path / "bin dir" / "fake imp bench", FAKE_BENCH_CODE)
        spaced_perf = make_executable(self.tmp_path / "perf dir" / "fake perf", FAKE_PERF_CODE)
        proc = self.run_profile(
            [
                "--planner", "informed_rrt_star",
                "--scene", "scenes/test/c1_b.scene",
                "--seed", "0",
                "--time-ms", "500",
                "--out-dir", str(out_dir),
                "--binary", str(spaced_bench),
                "--skip-build",
            ],
            {"PERF_BIN": str(spaced_perf)},
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        data = (out_dir / "perf.data").read_bytes()
        self.assertGreater(len(data), 0)
        self.assertNotIn(b"STALE", data)
        self.assertNotIn("STALE_REPORT", (out_dir / "perf_report.txt").read_text(encoding="utf-8"))
        meta = json.loads((out_dir / "metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["perf_data_bytes"], len(data))

    def test_ompl_rrtconnect_omits_rrt_star_flags(self):
        out_dir = self.tmp_path / "ompl_out"
        argv_log = self.tmp_path / "ompl_argv.log"
        proc = self.run_profile(
            [
                "--planner", "ompl_rrtconnect",
                "--scene", "scenes/test/c1_b.scene",
                "--seed", "3",
                "--time-ms", "250",
                "--out-dir", str(out_dir),
                "--binary", str(self.fake_bench),
                "--skip-build",
            ],
            {
                "PERF_BIN": str(self.fake_perf),
                "FAKE_BENCH_ARGV_LOG": str(argv_log),
            },
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        logged = argv_log.read_text(encoding="utf-8")
        self.assertNotIn("--gamma-factor", logged)
        self.assertNotIn("--goal-bias", logged)
        self.assertNotIn("--no-rewire", logged)
        meta = json.loads((out_dir / "metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["planner_options"], {"eta": 2.0, "log_interval_ms": 20, "clearance_step": 0.2})
        self.assertEqual(
            meta["run_csv_summary"],
            {
                "iter": None,
                "elapsed_ms": 14.5,
                "best_cost": 104.75,
                "collision_checks": 500,
                "nodes_expanded": 25,
                "peak_memory_kb": 6420,
            },
        )


if __name__ == "__main__":
    unittest.main()

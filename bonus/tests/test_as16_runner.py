"""Exercise the batch contract without running a VAMP planner"""

import contextlib
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_experiments as runner


class RunnerTests(unittest.TestCase):
    def test_matrix(self):
        runs = list(runner.matrix(False))
        self.assertEqual(len(set(runs)), 2250)
        self.assertEqual(sum(r[-1] == 10 for r in runs), 750)
        for problem, _, _, timeout in runs:
            self.assertEqual(timeout, 10 if problem.stem.startswith("table_pick_") else 100)
        self.assertEqual(len(list(runner.matrix(True))), 9)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.run_spec = next(runner.matrix(True))
        self.problem, self.planner, self.seed, _ = self.run_spec
        self.calls = 3
        self.cc_ms = .25

    def execute(self):
        return runner.execute("fake", self.root, *self.run_spec)

    def publish(self, command, **kwargs):
        main = Path(command[-1])
        name = self.problem.stem
        optimized = self.planner == "vamp_aorrtc" and self.cost == 2
        total = 4 if optimized else 1
        calls = self.calls + 6 if optimized else self.calls
        for file, header, row in [
            (main, runner.HEADER, [self.planner, name, 7, 0, 0, 2, 1, self.cost, "", "", self.calls, "", ""]),
            (Path(str(main) + ".profile.csv"), runner.PROFILE,
             [self.planner, name, 0, total, self.cc_ms, calls, self.cc_ms / total]),
        ]:
            with file.open("w", newline="") as stream:
                csv.writer(stream).writerows([header, row])
        solved = self.cost == 2
        meta = dict(problem=name, planner=self.planner, seed=0, run_id=0, max_iterations=5000,
                    max_samples=100000, profile_enabled=True, final_elapsed_ms=total,
                    final_iterations=18 if optimized else 2, final_cost=self.cost if solved else None,
                    first_solution_ms=1 if solved else None, first_solution_iter=2 if solved else None,
                    first_cc_calls=self.calls if solved else None)
        if optimized:
            meta["final_cost"] = 1.5
        Path(str(main) + ".meta").write_text(json.dumps(meta))

    def test_solved_resume_and_invalid_sidecar(self):
        self.cost = 2
        with patch.object(subprocess, "run", side_effect=self.publish) as child:
            self.assertEqual(self.execute(), "solved")
            self.assertEqual(self.execute(), "solved")
            self.assertEqual(child.call_count, 1)
            command = child.call_args.args[0]
            self.assertEqual(command[command.index("--problem") + 1], str(self.problem))
            self.assertEqual(child.call_args.kwargs["timeout"], 10)
            next(self.root.rglob("run.csv.profile.csv")).write_text("corrupt")
            with self.assertRaises(ValueError):
                self.execute()

    def test_unsolved_can_complete_without_collision_checks(self):
        self.cost = "inf"
        self.calls = self.cc_ms = 0
        with patch.object(subprocess, "run", side_effect=self.publish):
            self.assertEqual(self.execute(), "unsolved")

    def test_aorrtc_first_and_final_metrics_can_differ(self):
        self.cost = 2
        self.planner = "vamp_aorrtc"
        with patch.object(subprocess, "run", side_effect=self.publish):
            self.assertEqual(runner.execute("fake", self.root, self.problem, self.planner, 0, 10), "solved")

    def test_invalid_collision_profiles(self):
        self.cost = 2
        for self.calls, self.cc_ms, error in ((3, 2, "collision timings"), (0, 0, "no profiled")):
            with self.subTest(error=error), patch.object(subprocess, "run", side_effect=self.publish):
                with self.assertRaisesRegex(ValueError, error):
                    self.execute()
        self.assertFalse(list(self.root.rglob("status")))

    def make_build(self, name="build-panda-on", mode="Release", profiler="ON",
                   cxx_flags="-O3 -DNDEBUG -std=c++17", cxx_defines="-DVAMP_CC_PROFILE=1",
                   with_cache=True, with_flags=True):
        build = self.root / name
        binary = build / "bonus/imp_bonus_bench"
        binary.parent.mkdir(parents=True, exist_ok=True)
        binary.write_bytes(b"fake-elf")
        if with_cache:
            (build / "CMakeCache.txt").write_text(
                f"CMAKE_BUILD_TYPE:STRING={mode}\n"
                f"VAMP_CC_PROFILE:BOOL={profiler}\n"
                "VAMP_ARCH:STRING=-march=x86-64-v3\n"
                "CMAKE_CXX_COMPILER:FILEPATH=/usr/bin/c++\n"
            )
        if with_flags:
            flags = build / "bonus/CMakeFiles/imp_bonus_bench.dir/flags.make"
            flags.parent.mkdir(parents=True, exist_ok=True)
            flags.write_text(f"CXX_DEFINES = {cxx_defines}\nCXX_FLAGS = {cxx_flags}\n")
        return binary

    def test_build_provenance_rejects_missing_or_invalid_configurations(self):
        cases = (
            ("missing_cache", dict(with_cache=False), "Missing CMake build provenance"),
            ("missing_flags", dict(with_flags=False), "Missing CMake build provenance"),
            ("debug_cache", dict(mode="Debug"), "Release"),
            ("profiler_off_cache", dict(profiler="OFF"), "profiler ON"),
            ("debug_flags", dict(cxx_flags="-g -std=c++17"), "Release compile flags"),
            ("o2_flags", dict(cxx_flags="-O2 -DNDEBUG -std=c++17"), "Release compile flags"),
            ("profiler_off_flags", dict(cxx_defines=""), "profiler ON compile definition"),
        )
        for label, options, error in cases:
            binary = self.make_build(name=label, **options)
            with self.subTest(case=label), self.assertRaisesRegex(ValueError, error):
                runner.provenance(binary, [self.run_spec])

    def test_build_provenance_rejects_checker_beside_benchmark(self):
        binary = self.make_build()
        checker = binary.with_name("imp_check_panda_problem")
        checker.touch()
        alias = self.root / binary.name
        alias.symlink_to(checker)
        for path in (checker, alias):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "Expected imp_bonus_bench"):
                runner.build_provenance(path)

    def test_valid_release_profiler_on_provenance_is_accepted(self):
        binary = self.make_build()
        real_read_text = Path.read_text
        linux_files = {
            "/proc/cpuinfo": "model name\t: Test x86-64-v3 CPU\n",
            "/proc/meminfo": "MemTotal:        8011992 kB\n",
            "/etc/os-release": 'PRETTY_NAME="Ubuntu 22.04 LTS"\n',
        }

        def fake_read_text(path, *args, **kwargs):
            if str(path) in linux_files:
                return linux_files[str(path)]
            return real_read_text(path, *args, **kwargs)

        with patch.object(Path, "read_text", fake_read_text):
            record = runner.provenance(binary, [self.run_spec])
        self.assertTrue(record["profile_enabled"])
        self.assertIn("CMAKE_BUILD_TYPE:STRING=Release", record["build_cache"])
        self.assertIn("VAMP_CC_PROFILE:BOOL=ON", record["build_cache"])
        self.assertIn("-DVAMP_CC_PROFILE=1", record["compile_flags"])
        self.assertEqual(record["ram"], "MemTotal:        8011992 kB")
        self.assertEqual(record["planners"], list(runner.PLANNERS))

    def test_dry_run_does_not_require_binary_or_build_directory(self):
        missing = self.root / "nonexistent/imp_bonus_bench"
        for extra, expected in (([], 2250), (["--pilot"], 9)):
            output = io.StringIO()
            argv = ["runner", "--dry-run", "--binary", str(missing), *extra]
            with self.subTest(extra=extra), patch.object(sys, "argv", argv), \
                    contextlib.redirect_stdout(output):
                runner.main()
            lines = output.getvalue().splitlines()
            self.assertEqual(lines[0], f"runs={expected}")
            self.assertEqual(len(lines) - 1, expected)

    def test_invalid_metadata_is_logged_as_an_operational_error(self):
        argv = ["runner", "--pilot", "--output", str(self.root)]
        self.cost = 2

        def malformed(command, **kwargs):
            self.publish(command, **kwargs)
            path = Path(command[-1] + ".meta")
            meta = json.loads(path.read_text())
            meta["final_cost"] = "unknown"
            path.write_text(json.dumps(meta))

        with patch.object(sys, "argv", argv), patch.object(runner, "provenance", return_value={}), \
                patch.object(subprocess, "run", side_effect=malformed):
            with self.assertRaisesRegex(SystemExit, "Operational error"):
                runner.main()
        error = json.loads((self.root / "pilot/errors.jsonl").read_text())
        self.assertEqual((error["problem"], error["planner"], error["seed"]),
                         (self.problem.stem, self.planner, self.seed))
        self.assertFalse(list(self.root.rglob("status")))

    def test_resume_rejects_wrong_problem_or_profiler_metadata(self):
        self.cost = 2
        with patch.object(subprocess, "run", side_effect=self.publish) as child:
            self.assertEqual(self.execute(), "solved")
            path = next(self.root.rglob("run.csv.meta"))
            meta = json.loads(path.read_text())
            for fields in ({"problem": "upstream_panda_cage"}, {"profile_enabled": False}):
                path.write_text(json.dumps({**meta, **fields}))
                with self.subTest(fields=fields), self.assertRaisesRegex(ValueError, "identity or settings"):
                    self.execute()
            self.assertEqual(child.call_count, 1)

    def test_timeout(self):
        with patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("fake", 10)) as child:
            self.assertEqual(self.execute(), "timeout")
            self.assertEqual(self.execute(), "timeout")
            self.assertEqual(child.call_count, 1)
            self.assertFalse(list(self.root.rglob("*.csv")))

    def test_external_deadline_kills_child(self):
        binary = self.root / "slow"
        binary.write_text("#!/bin/sh\nexec sleep 2\n")
        binary.chmod(0o755)
        self.assertEqual(runner.execute(binary, self.root, *self.run_spec[:3], .05), "timeout")
        self.assertFalse(list(self.root.rglob("*.csv")))

    def test_failure_can_retry(self):
        with patch.object(subprocess, "run", side_effect=subprocess.CalledProcessError(3, "fake")):
            with self.assertRaises(subprocess.CalledProcessError):
                self.execute()
        self.assertFalse(list(self.root.rglob("status")))
        self.cost = "inf"
        with patch.object(subprocess, "run", side_effect=self.publish):
            self.assertEqual(self.execute(), "unsolved")

    def test_resume_allows_memtotal_variation_without_overwriting_manifest(self):
        argv = ["runner", "--pilot", "--output", str(self.root)]
        base = dict(revision="9bc36f0", binary_sha256="bin1", runner_sha256="run1",
                    build_cache=["CMAKE_BUILD_TYPE:STRING=Release", "VAMP_CC_PROFILE:BOOL=ON"],
                    compile_flags="CXX_DEFINES = -DVAMP_CC_PROFILE=1\nCXX_FLAGS = -O3 -DNDEBUG\n",
                    problems={"table_pick_01": "prob1"}, planners=list(runner.PLANNERS),
                    runs=9, seeds=[0], timeouts=runner.TIMEOUTS, max_iterations=5000,
                    max_samples=100000, profile_enabled=True, machine="as16-bench",
                    ram="MemTotal:        8011992 kB")
        resumed = {**base, "ram": "MemTotal:        8012000 kB"}
        manifest = self.root / "pilot/manifest.json"
        with patch.object(sys, "argv", argv), patch.object(runner, "execute", return_value="timeout"), \
                patch.object(runner, "provenance", side_effect=[base, resumed]):
            runner.main()
            original = manifest.read_text()
            runner.main()
        self.assertEqual(manifest.read_text(), original)
        self.assertEqual(json.loads(original)["ram"], "MemTotal:        8011992 kB")

    def test_resume_rejects_boolean_integer_substitutions(self):
        current = {"profile_enabled": True, "seeds": [0]}
        manifest = self.root / "pilot/manifest.json"
        manifest.parent.mkdir()
        argv = ["runner", "--pilot", "--output", str(self.root)]
        for field, value in (("profile_enabled", 1), ("seeds", [False])):
            saved = json.dumps({**current, field: value})
            manifest.write_text(saved)
            with self.subTest(field=field), patch.object(sys, "argv", argv), \
                    patch.object(runner, "provenance", return_value=current), patch.object(runner, "execute") as run:
                with self.assertRaisesRegex(ValueError, "Resume provenance mismatch"):
                    runner.main()
                run.assert_not_called()
                self.assertEqual(manifest.read_text(), saved)

    def test_provenance_mismatch_blocks_resume(self):
        argv = ["runner", "--pilot", "--output", str(self.root)]
        base = dict(revision="old", binary_sha256="bin1", runner_sha256="run1",
                    build_cache=["CMAKE_BUILD_TYPE:STRING=Release", "VAMP_CC_PROFILE:BOOL=ON"],
                    compile_flags="CXX_DEFINES = -DVAMP_CC_PROFILE=1\nCXX_FLAGS = -O3 -DNDEBUG\n",
                    problems={"table_pick_01": "prob1"}, machine="as16-bench",
                    ram="MemTotal:        8011992 kB")
        with patch.object(sys, "argv", argv), patch.object(runner, "execute", return_value="timeout"), \
                patch.object(runner, "provenance", return_value=base):
            runner.main()
        for field, value in (("revision", "new"), ("binary_sha256", "bin2"),
                             ("runner_sha256", "run2"), ("machine", "other-host"),
                             ("compile_flags", "CXX_FLAGS = -g\n")):
            changed = {**base, field: value}
            with self.subTest(field=field), patch.object(sys, "argv", argv), \
                    patch.object(runner, "execute", return_value="timeout"), \
                    patch.object(runner, "provenance", return_value=changed):
                with self.assertRaisesRegex(ValueError, "provenance"):
                    runner.main()

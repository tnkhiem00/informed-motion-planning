"""Exercise the batch contract without running a VAMP planner"""

import csv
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

    def test_invalid_build_cache(self):
        binary = self.root / "bonus/imp_bonus_bench"
        cache = self.root / "CMakeCache.txt"
        for mode, profiler, error in (("Debug", "ON", "Release"), ("Release", "OFF", "profiler ON")):
            cache.write_text(f"CMAKE_BUILD_TYPE:STRING={mode}\nVAMP_CC_PROFILE:BOOL={profiler}\n")
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, error):
                runner.provenance(binary, [self.run_spec])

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

    def test_provenance_mismatch_blocks_resume(self):
        argv = ["runner", "--pilot", "--output", str(self.root)]
        with patch.object(sys, "argv", argv), patch.object(runner, "execute", return_value="timeout"), \
                patch.object(runner, "provenance", side_effect=[{"revision": "old"}, {"revision": "new"}]):
            runner.main()
            with self.assertRaisesRegex(ValueError, "provenance"):
                runner.main()

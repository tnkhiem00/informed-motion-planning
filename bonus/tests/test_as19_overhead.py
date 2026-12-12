"""Guard the AS19 ON/OFF comparison against different solve outcomes"""

import contextlib
import csv
import importlib.util
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


MODULE = Path(__file__).resolve().parents[1] / "measure_overhead.py"
spec = importlib.util.spec_from_file_location("measure_overhead", MODULE)
overhead = importlib.util.module_from_spec(spec)
spec.loader.exec_module(overhead)


class OverheadTests(unittest.TestCase):
    def compare(self, statuses, *, planner="vamp_rrtc", off_fields=None, on_fields=None,
                error=None):
        def fake_run(binary, _planner, seed, _iterations, _samples, _problem):
            solved = statuses[seed][0 if binary == "off" else 1]
            if solved is None:
                raise overhead.subprocess.TimeoutExpired(binary, 10)
            cost = "3" if solved else "inf"
            row = {"total_ms": str(10 + seed + (binary == "on")),
                   "best_cost": cost, "solved": solved,
                   "final_cost": "2" if solved and planner == "vamp_aorrtc" else cost,
                   "cc_calls": "0" if binary == "off" else "2", "iter": "10"}
            row.update((off_fields if binary == "off" else on_fields) or {})
            return row

        output, errors = io.StringIO(), io.StringIO()
        argv = [str(MODULE), "--off", "off", "--on", "on", "--planner", planner,
                "--seeds", str(len(statuses))]
        with patch.object(sys, "argv", argv), patch.object(overhead, "run", side_effect=fake_run), \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            if error:
                with self.assertRaisesRegex(RuntimeError, error):
                    overhead.main()
            else:
                overhead.main()
        return list(csv.DictReader(io.StringIO(output.getvalue()))), errors.getvalue()

    def test_mismatched_pair_is_excluded_and_statuses_are_separate(self):
        rows, summary = self.compare([(True, True), (True, False), (False, False)])
        self.assertEqual(rows[1]["overhead_pct"], "")
        self.assertNotEqual(rows[0]["overhead_pct"], "")
        self.assertIn("status=solved pairs=1", summary)
        self.assertIn("status=unsolved pairs=1", summary)
        self.assertIn("warning=single_pair_not_representative", summary)
        self.assertIn("mismatched_pairs=1", summary)

    def test_overhead_above_threshold_requires_calibration(self):
        _, summary = self.compare([(True, True)] * 2, on_fields={"total_ms": "20"})
        self.assertIn("clock_cost_calibration_required=true", summary)

    def test_timeout_pairs_are_distinct_from_outcome_mismatches(self):
        rows, summary = self.compare([(True, True), (True, None), (None, False), (None, None),
                                      (True, False)])
        self.assertEqual(len(rows), 5)
        self.assertEqual([r["overhead_pct"] for r in rows[1:]], [""] * 4)
        self.assertEqual([r["on_solved"] for r in rows[1:4]], ["timeout", "False", "timeout"])
        self.assertEqual([r["off_ms"] for r in rows[1:4]], ["11", "", ""])
        self.assertEqual([r["on_ms"] for r in rows[1:4]], ["", "13", ""])
        self.assertIn("status=solved pairs=1", summary)
        self.assertIn("timeout_pairs=3 mismatched_pairs=1", summary)

    def test_all_on_timeouts_preserve_raw_rows_without_a_median(self):
        rows, summary = self.compare([(None, None), (True, None)], error="insufficient data")
        self.assertEqual(len(rows), 2)
        self.assertIn("timeout_pairs=2 mismatched_pairs=0", summary)
        self.assertNotIn("solve outcomes differ", summary)
        self.assertNotIn("median_overhead", summary)

    def test_all_mismatched_pairs_have_no_misleading_median(self):
        _, summary = self.compare([(True, False), (False, True)], error="insufficient data")
        self.assertIn("mismatched_pairs=2", summary)
        self.assertNotIn("median_overhead", summary)

    def test_nonzero_exit_is_an_execution_error_even_when_unsolved(self):
        completed = type("Completed", (), {"returncode": 4,
            "stdout": "best_cost,total_ms,cc_calls,iter\ninf,10,0,10\n", "stderr": ""})()
        with patch.object(overhead.subprocess, "run", return_value=completed):
            with self.assertRaisesRegex(RuntimeError, r"failed \(4\)"):
                overhead.run("binary", "vamp_rrtc", 0, 100, 100000)

    def test_off_binary_must_not_count_checks(self):
        self.compare([(True, None)] * 2, off_fields={"cc_calls": "2"}, error="OFF binary counted")

    def test_on_binary_must_count_checks(self):
        self.compare([(True, True)] * 2, on_fields={"cc_calls": "0"}, error="ON binary counted no")

    def test_aorrtc_pairs_use_both_costs_and_full_solve_iterations(self):
        self.compare([(True, True)] * 2, planner="vamp_aorrtc")
        for fields in ({"iter": "11"}, {"final_cost": "1.5"}, {"best_cost": "3.1"}):
            with self.subTest(fields=fields):
                self.compare([(True, True)] * 2, planner="vamp_aorrtc", on_fields=fields,
                             error="planner result differs")

    def test_official_problem_command_and_diagnostic_identity(self):
        header = "planner,problem_id,seed,iter,total_ms,best_cost,final_cost,cc_calls"
        for env, seconds in (("table_pick", 10), ("bookshelf_small", 100), ("cage", 100)):
            problem = MODULE.parent / "problems" / f"{env}_01.prob"
            args = ("bench", "vamp_aorrtc", 0, 5000, 100000, problem)
            completed = overhead.subprocess.CompletedProcess([], 0, stdout=(
                f"{header}\nvamp_aorrtc,{problem.stem},0,28,10,3,2,100\n"))
            with self.subTest(env=env), patch.object(overhead.subprocess, "run", return_value=completed) as child:
                self.assertTrue(overhead.run(*args)["solved"])
                child.assert_called_once_with(
                    ["bench", "--planner", "vamp_aorrtc", "--seed", "0", "--max-iterations", "5000",
                     "--max-samples", "100000", "--problem", str(problem)],
                    capture_output=True, text=True, timeout=seconds, check=False)
                completed.stdout = completed.stdout.replace(problem.stem, "upstream_panda_cage")
                with self.assertRaisesRegex(RuntimeError, "identity"):
                    overhead.run(*args)


if __name__ == "__main__":
    unittest.main()

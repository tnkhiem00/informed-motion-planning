"""Guard the AS19 ON/OFF comparison against different solve outcomes."""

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
    def compare(self, statuses, override=None):
        def fake_run(binary, _planner, seed, _iterations):
            solved = statuses[seed][0 if binary == "off" else 1]
            return {"total_ms": str(10 + seed + (binary == "on")),
                    "best_cost": "1" if solved else "inf", "solved": solved,
                    "cc_calls": "0" if binary == "off" else "2", "iter": "10"}

        output, errors = io.StringIO(), io.StringIO()
        argv = [str(MODULE), "--off", "off", "--on", "on", "--planner", "vamp_rrtc",
                "--seeds", str(len(statuses))]
        with patch.object(sys, "argv", argv), patch.object(overhead, "run", side_effect=override or fake_run), \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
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

    def test_all_mismatched_pairs_have_no_misleading_median(self):
        with self.assertRaisesRegex(RuntimeError, "No ON/OFF pairs"):
            self.compare([(True, False), (False, True)])

    def test_nonzero_exit_is_an_execution_error_even_when_unsolved(self):
        completed = type("Completed", (), {"returncode": 4,
            "stdout": "best_cost,total_ms,cc_calls,iter\ninf,10,0,10\n", "stderr": ""})()
        with patch.object(overhead.subprocess, "run", return_value=completed):
            with self.assertRaisesRegex(RuntimeError, r"failed \(4\)"):
                overhead.run("binary", "vamp_rrtc", 0, 100)

    def test_off_binary_must_not_count_checks(self):
        def counted(_binary, _planner, _seed, _iterations):
            return {"total_ms": "10", "best_cost": "1", "solved": True,
                    "cc_calls": "2", "iter": "10"}
        with self.assertRaisesRegex(RuntimeError, "OFF binary counted"):
            self.compare([(True, True), (True, True)], counted)

    def test_on_binary_must_count_checks(self):
        def no_checks(binary, _planner, _seed, _iterations):
            return {"total_ms": "10", "best_cost": "1", "solved": True,
                    "cc_calls": "0", "iter": "10"}
        with self.assertRaisesRegex(RuntimeError, "ON binary counted no"):
            self.compare([(True, True), (True, True)], no_checks)

    def test_matching_status_with_different_iterations_is_rejected(self):
        def diverged(binary, _planner, _seed, _iterations):
            return {"total_ms": "10", "best_cost": "1", "solved": True,
                    "cc_calls": "0" if binary == "off" else "2",
                    "iter": "10" if binary == "off" else "11"}
        with self.assertRaisesRegex(RuntimeError, "planner result differs"):
            self.compare([(True, True), (True, True)], diverged)


if __name__ == "__main__":
    unittest.main()

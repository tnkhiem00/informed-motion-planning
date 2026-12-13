"""Regression tests for Panda benchmark analysis."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bonus


class AS20Test(unittest.TestCase):
    def test_cdf_with_tied_times_and_failure(self):
        x, y = bonus.success_curve(np.array([1., 1., 3., np.inf]), 10)
        np.testing.assert_array_equal(x, [0, 1, 3, 10])
        np.testing.assert_array_equal(y, [0, .5, .75, .75])
        x, y = bonus.success_curve(np.array([np.inf]), 10)
        np.testing.assert_array_equal(x, [0, 10])
        np.testing.assert_array_equal(y, [0, 0])

    def mixed_runs(self):
        return pd.DataFrame([
            ("cage", "vamp_rrtc", "solved", .25, 2.5, 10, 100),
            ("cage", "vamp_rrtc", "unsolved", .40, 4, 10, 100),
            ("cage", "vamp_rrtc", "timeout", np.nan, np.nan, np.nan, np.nan),
            ("cage", "vamp_fcit", "solved", .30, 3, 10, 100),
        ], columns=bonus.GROUP + ["status", "cc_fraction", "cc_ms", "total_ms", "cc_calls"])

    def overhead(self):
        return pd.DataFrame([("cage", "vamp_rrtc", "solved", 20)],
                            columns=bonus.GROUP + ["status", "overhead_pct"])

    def test_no_clock_blanks_entire_affected_cell(self):
        runs = self.mixed_runs()
        bonus.correct_fractions(runs, self.overhead(), None)
        self.assertTrue(runs.loc[:2, "cc_fraction_corrected"].isna().all())
        self.assertAlmostEqual(runs.loc[3, "cc_fraction_corrected"], .30)
        self.assertAlmostEqual(runs.loc[1, "cc_fraction"], .40)

    def test_with_clock_preserves_unmeasured_state_and_timeout(self):
        runs = self.mixed_runs()
        bonus.correct_fractions(runs, self.overhead(), 10000)
        np.testing.assert_allclose(runs.cc_fraction_corrected, [1.5 / 8, .40, np.nan, .30])

    def test_rejects_nonpositive_corrected_total(self):
        with self.assertRaisesRegex(ValueError, "nonpositive total"):
            bonus.correct_fractions(self.mixed_runs(), self.overhead(), 50000)

    def test_rejects_overhead_file_without_usable_pairs(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "revision.txt").write_text("rev\n")
            (root / "binaries.sha256").write_text("off  off-binary\non  on-binary\n")
            (root / "table_pick_vamp_fcit.csv").write_text(
                "planner,seed,off_ms,on_ms,off_solved,on_solved\n"
                + "".join(f"vamp_fcit,{seed},1,,True,timeout\n" for seed in range(5))
                + "".join(f"vamp_fcit,{seed},1,1,True,False\n" for seed in range(5, 10))
            )
            manifest = dict(revision="rev", binary_sha256="on")
            with self.assertRaisesRegex(ValueError, "No valid ON/OFF pairs.*table_pick_vamp_fcit"):
                bonus.load_overhead(root, manifest)

    def test_holm_is_monotone_and_restores_comparison_order(self):
        runs = pd.DataFrame([
            dict(environment="cage", problem="cage_01", planner=planner, status="solved",
                 time_ms=1., cost=2., cc_fraction=.3, cc_fraction_corrected=.3)
            for planner in bonus.PLANNERS
        ])
        p_values = [.04, .01, .9, .02]
        with patch.object(bonus, "mannwhitneyu", side_effect=[
            (0., value) for value in p_values
        ]):
            _, comparisons = bonus.summarize(runs)
        np.testing.assert_allclose(comparisons.p_holm, [.08, .04, .9, .06])


if __name__ == "__main__":
    unittest.main()

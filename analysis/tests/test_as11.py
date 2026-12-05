"""Regression tests for AS11 budget semantics and summary statistics."""
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from load import load, read_run
from planner_arena import export
from stats import analyze, quartiles, success_interval


class AS11Test(unittest.TestCase):
    def test_known_statistics(self):
        self.assertEqual(quartiles([4, 6, np.inf, np.inf, np.inf]), (np.inf, 6, np.inf))
        rate, low, high = success_interval(0, 5)
        self.assertEqual((rate, low), (0, 0))
        self.assertAlmostEqual(high, 1 - .025 ** (1 / 5))

    def test_manifest_budget_and_database(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            entries = []
            for planner, first, observations in [
                ("rrt_star", 35, [
                    "1,20,inf,,,4,2,", "2,40,8,1,0,8,3,", "3,110,5,1,0,12,4,123",
                ]),
                ("ompl_rrtconnect", 115, [
                    ",20,inf,,,,,", ",100,inf,,,,,", ",125,6,1,0,7,4,321",
                ]),
                ("ompl_rrtconnect", 35, [
                    ",20,inf,,,,,", ",36,6,1,0,7,4,321", ",100,6,1,0,,,",
                ]),
            ]:
                seed = len(entries)
                csv_path, meta_path = root / f"{seed}.csv", root / f"{seed}.meta"
                identity = dict(planner=planner, scene_id="scene", dim=2, seed=seed, run_id=seed)
                header = ("planner,scene_id,dim,seed,run_id,iter,elapsed_ms,best_cost,clearance,"
                          "smoothness,collision_checks,nodes_expanded,peak_memory_kb\n")
                prefix = ",".join(map(str, identity.values()))
                csv_path.write_text(header + "".join(f"{prefix},{row}\n" for row in observations))
                actual = next(row for row in observations if not row.endswith(","))
                meta = dict(identity, max_time_ms=100, first_solution_ms=first,
                            elapsed_ms=actual.split(",")[1], log_interval_ms=20)
                meta_path.write_text("".join(f"{key}={value}\n" for key, value in meta.items()))
                entries.append(dict(identity, csv=csv_path.name, meta=meta_path.name,
                                    experiment="main", options={"max_time_ms": 100, "log_interval_ms": 20}))

            (root / "as13_manifest.json").write_text(json.dumps(dict(schema_version=1, runs=entries)))
            optimal = root / "optimal.csv"
            optimal.write_text("scene_id,c_star\nscene,4\n")
            runs, points, timing = load(root, optimal)
            self.assertEqual(list(runs.cost), [8, np.inf, 6])
            self.assertEqual(list(runs.elapsed_ms), [110, 125, 36])
            self.assertEqual(list(runs.peak_memory_kb), [123, 321, 321])
            self.assertEqual(list(runs.first_solution_ms), [35, np.inf, 35])
            self.assertEqual(list(timing.seed.unique()), [0])
            self.assertEqual(points.loc[(points.seed == 2) & (points.time_ms == 35), "gap"].item(), .5)

            summary, tests, curves = analyze(runs, points)
            ompl = summary.loc[summary.planner == "ompl_rrtconnect"].iloc[0]
            self.assertEqual((ompl.success_rate, ompl.cost_mean, ompl.cost_median), (.5, 6, np.inf))
            self.assertEqual(len(tests), 2)
            self.assertTrue(tests.p_value.eq(1).all())
            self.assertEqual(len(curves), 202)

            database = root / "nested" / "test.db"
            for _ in range(2):
                export(database, runs, points)
            with sqlite3.connect(database) as db:
                self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
                self.assertEqual(db.execute("SELECT solved, solution_length, time FROM runs ORDER BY id")
                                 .fetchall(), [(1, 8, .11), (0, None, .125), (1, 6, .036)])
                self.assertEqual(db.execute("SELECT COUNT(*) FROM progress").fetchone(), (303,))


    def test_clock_jitter_and_unobserved_budget_cost(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            identity = dict(planner="rrt_star", scene_id="c3_4d_a", dim=4, seed=0, run_id=0)
            entry = dict(identity, csv="run.csv", meta="run.meta", experiment="main",
                         options={"max_time_ms": 100.5, "log_interval_ms": 20.1})
            header = ("planner,scene_id,dim,seed,run_id,iter,elapsed_ms,best_cost,clearance,"
                      "smoothness,collision_checks,nodes_expanded,peak_memory_kb\n")
            prefix = ",".join(map(str, identity.values()))
            for first, completion, expected, expected_clearance in [
                (10, 100.501, 6, .3),       # Completion jitter
                (10, 101, 8, .2),           # Completion outside tolerance
                (95, 101, np.nan, np.nan),  # Solution known, cost unobserved at budget
                (100.501, 100.502, np.inf, np.nan),  # Exact solution is late
            ]:
                with self.subTest(first=first, completion=completion):
                    early = "8,.2,.4" if first < 20.1 else "inf,,"
                    observations = [f"2,20.101,{early},8,3,",
                                    f"3,{completion},6,.3,.5,12,4,123"]
                    (root / "run.csv").write_text(
                        header + "".join(f"{prefix},{row}\n" for row in observations)
                    )
                    meta = dict(identity, max_time_ms=100.5, first_solution_ms=first,
                                elapsed_ms=completion, log_interval_ms=20.1)
                    (root / "run.meta").write_text("".join(f"{k}={v}\n" for k, v in meta.items()))
                    run, samples, _ = read_run(root, entry)
                    np.testing.assert_equal(run["cost"], expected)
                    np.testing.assert_equal(run["clearance"], expected_clearance)
                    self.assertEqual(run["solved"], first <= 100.5)
                    self.assertEqual(run["elapsed_ms"], completion)
                    if first < 20.1:
                        self.assertEqual(samples.iloc[20].cost, 8)

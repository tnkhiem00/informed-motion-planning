"""Regression checks for AS14 data integrity without running planners."""

import csv
import io
import json
import shlex
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import tune_as14 as tune  # noqa: E402


class TuneAS14Test(unittest.TestCase):
    def test_evaluation_scene_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "outside frozen AS14 tune manifest"):
            tune.scene_path("c1_a.scene")

    def test_final_measurement_is_used_before_replayed_grid_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "run.csv"
            csv_path.write_text(
                "planner,scene_id,dim,seed,run_id,best_cost,peak_memory_kb\n"
                "rrt_star,c1_a_tune,2,0,0,71,100\n"
                "rrt_star,c1_a_tune,2,0,0,inf,\n", encoding="utf-8")
            csv_path.with_suffix(".meta").write_text(
                "planner=rrt_star\nscene_id=c1_a_tune\ndim=2\nseed=0\nrun_id=0\n",
                encoding="utf-8")
            _, row, cost = tune.read_run(csv_path)
            self.assertEqual(row["peak_memory_kb"], "100")
            self.assertEqual(cost, 71)

    def test_dry_run_preserves_incomplete_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo with spaces"
            root.mkdir()
            binary = root / "imp_bench"
            binary.touch()
            scene = root / "c1_a_tune.scene"
            scene.touch()
            output = root / "incomplete.csv"
            output.write_text("keep me", encoding="utf-8")
            args = SimpleNamespace(binary=str(binary), stage="eta", eta=None,
                                   gamma_factor=None, goal_bias=None, dry_run=True)
            candidate = (1.0, 1.1, 0.05, 2000, "rrt_star", "c1_a_tune.scene", 0)
            with patch.object(tune, "candidate_runs", return_value=iter((candidate,))), \
                    patch.object(tune, "scene_path", return_value=scene), \
                    patch.object(tune, "output_path", return_value=output):
                printed = io.StringIO()
                with redirect_stdout(printed):
                    tune.run(args)
            self.assertEqual(output.read_text(encoding="utf-8"), "keep me")
            self.assertEqual(shlex.split(printed.getvalue().splitlines()[1])[0], str(binary))

    def test_summary_formats_floats_and_rejects_wrong_fixed_flags(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root / "results" / "raw" / "as14"
            csv_path = (raw / "eta" / "eta1_gamma1.1_bias0.05_time2000" /
                        "rrt_star" / "c1_a_tune_seed0.csv")
            csv_path.parent.mkdir(parents=True)
            csv_path.write_text(
                "planner,scene_id,dim,seed,run_id,best_cost,peak_memory_kb\n"
                "rrt_star,c1_a_tune,2,0,0,71,100\n", encoding="utf-8")
            meta_text = (
                "planner=rrt_star\nscene_id=c1_a_tune\ndim=2\nseed=0\nrun_id=0\n"
                "eta=1\ngamma_factor=1.1000000000000001\n"
                "goal_bias=0.050000000000000003\nmax_time_ms=2000\n"
                "rewire=true\nlog_interval_ms=20\nclearance_step=0.10000000000000001\n"
                "max_iterations=\nmax_collision_checks=\nfirst_solution_ms=5\n"
                "elapsed_ms=2000\nstop_reason=time_limit\n")
            meta_path = csv_path.with_suffix(".meta")
            meta_path.write_text(meta_text, encoding="utf-8")
            context = raw / "run_context.json"
            context.write_text(json.dumps({"binary": "./build-docker/imp_bench"}),
                               encoding="utf-8")
            tables = root / "results" / "tables"
            scene = root / "scenes" / "tune" / "c1_a_tune.scene"
            with patch.object(tune.cfg, "ROOT", root), \
                    patch.object(tune, "RAW", raw), \
                    patch.object(tune, "CONTEXT", context), \
                    patch.object(tune, "TABLES", tables), \
                    patch.object(tune, "scene_path", return_value=scene):
                tune.summarize(SimpleNamespace(binary=None))
                with (tables / "as14_tuning.csv").open(newline="", encoding="utf-8") as stream:
                    row = next(csv.DictReader(stream))
                self.assertEqual((row["eta"], row["gamma_factor"], row["goal_bias"]),
                                 ("1", "1.1", "0.05"))
                meta_path.write_text(meta_text.replace("max_iterations=\n",
                                                       "max_iterations=10\n"), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "max_iterations"):
                    tune.summarize(SimpleNamespace(binary=None))
                meta_path.write_text(meta_text.replace("gamma_factor=1.1000000000000001",
                                                       "gamma_factor=2"), encoding="utf-8")
                wrong_grid = (csv_path.parents[1].parent / "eta1_gamma2_bias0.05_time2000" /
                              csv_path.parent.name / csv_path.name)
                wrong_grid.parent.mkdir(parents=True)
                csv_path.rename(wrong_grid)
                meta_path.rename(wrong_grid.with_suffix(".meta"))
                with self.assertRaisesRegex(ValueError, "Unexpected AS14 parameter grid"):
                    tune.summarize(SimpleNamespace(binary=None))

    def test_resume_rejects_changed_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory)
            context = raw / "run_context.json"
            context.write_text(json.dumps({"binary_sha256": "old"}), encoding="utf-8")
            with patch.object(tune, "RAW", raw), \
                    patch.object(tune, "CONTEXT", context), \
                    patch.object(tune, "current_context",
                                 return_value={"binary_sha256": "new"}):
                with self.assertRaisesRegex(ValueError, "run context differs"):
                    tune.ensure_context(raw / "imp_bench")

    def test_docs_only_commit_does_not_invalidate_raw_runs(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory)
            context = raw / "run_context.json"
            measured = {"binary": "./imp_bench", "binary_sha256": "same",
                        "host": "same", "cpu": "same", "inputs_sha256": "same"}
            context.write_text(json.dumps({**measured, "commit": "before"}),
                               encoding="utf-8")
            with patch.object(tune, "RAW", raw), \
                    patch.object(tune, "CONTEXT", context), \
                    patch.object(tune, "current_context",
                                 return_value={**measured, "commit": "after"}):
                tune.ensure_context(raw / "imp_bench")


if __name__ == "__main__":
    unittest.main()

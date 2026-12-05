import csv
import io
import json
import shutil
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_experiments as runner
from experiments import ABLATION, INFORMED, OMPL, OFFICIAL, matrix
from as13_validation import HEADER, inspect


class MatrixTest(unittest.TestCase):
    def test_main_and_ablation(self):
        runs = matrix(Path("/bin/bench"), Path("/output"))
        main = [r for r in runs if r["experiment"] == "main"]
        ablation = [r for r in runs if r["variant"]]
        self.assertEqual((len(main), len(ablation)), (1800, 350))
        self.assertEqual(len({r[k] for r in runs for k in ("csv", "meta")}), 4300)
        self.assertEqual(Counter(r["dim"] for r in main), {2: 1200, 3: 300, 4: 300})
        for subset, budget in ((main, 5400000), (ablation, 700000)):
            self.assertEqual(sum(r["options"]["max_time_ms"] for r in subset), budget)
        for run in runs:
            self.assertEqual(run["scene_file"], f"scenes/test/{run['scene_id']}.scene")
            self.assertEqual(run["seed"], run["run_id"])
            self.assertIn(run["seed"], range(50))
            self.assertEqual(run["csv"], f"{run['experiment']}/{run['planner']}/{run['scene_id']}_{run['seed']}.csv")
        self.assertEqual({r["scene_id"] for r in main},
                         set("c1_a c1_b c1_c c2_w02 c2_w06 c2_w12 c3_2d_a c3_2d_b "
                             "c3_3d_a c3_3d_b c3_4d_a c3_4d_b".split()))
        self.assertEqual({r["planner"] for r in main}, {"rrt_star", INFORMED, OMPL})
        self.assertEqual(Counter(r["variant"] for r in ablation), {k: 50 for k in ABLATION})
        expected = {"reference": (1.1, .2, True), "gamma_05": (.5, .2, True),
                    "gamma_2": (2, .2, True), "gamma_4": (4, .2, True),
                    "bias_0": (1.1, 0, True), "bias_005": (1.1, .05, True),
                    "no_rewire": (1.1, .2, False)}
        for r in ablation:
            self.assertEqual((r["scene_id"], r["dim"], r["planner"]), ("c1_b", 2, INFORMED))
            self.assertEqual(tuple(r["options"][k] for k in ("gamma_factor", "goal_bias", "rewire")),
                             expected[r["variant"]])
            self.assertEqual(r["experiment"], "ablation_" + r["variant"])

    def test_commands(self):
        for r in matrix(Path("/bin/bench"), Path("/output")):
            argv = r["argv"]
            for key, value in (("--eta", 2), ("--clearance-step", .2), ("--log-interval-ms", 20),
                               ("--time-ms", 2000 if r["dim"] == 2 else 5000)):
                self.assertEqual(float(argv[argv.index(key)+1]), value)
            for flag in ("--dump-tree", "--max-iterations", "--max-collision-checks"):
                self.assertNotIn(flag, argv)
            self.assertEqual("--no-rewire" in argv, r["variant"] == "no_rewire")
            for flag in ("--gamma-factor", "--goal-bias"):
                self.assertEqual(flag in argv, r["planner"] != OMPL)

    def test_dry_run_and_pilot_roots(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "new"
            for group, summary in (("main", "1800 files=3600 nominal_ms=5400000"),
                                   ("ablation", "350 files=700 nominal_ms=700000")):
                with redirect_stdout(io.StringIO()) as output, patch.object(runner.subprocess, "Popen") as proc:
                    self.assertEqual(runner.main(["--dry-run", "--output-root", str(root),
                                                  "--experiment", group]), 0)
                proc.assert_not_called()
                self.assertIn(summary, output.getvalue())
                self.assertFalse(root.exists())
        with redirect_stderr(io.StringIO()):
            for root in (OFFICIAL, OFFICIAL / "as12"):
                self.assertEqual(runner.main(["--pilot", "--dry-run", "--output-root", str(root)]), 1)

    def test_pilot_rejects_symlink_to_official_storage(self):
        with tempfile.TemporaryDirectory() as directory:
            storage = Path(directory) / "storage"
            storage.mkdir()
            raw = Path(directory) / "raw"
            raw.symlink_to(storage, target_is_directory=True)
            with patch.object(runner, "OFFICIAL", raw), redirect_stderr(io.StringIO()):
                self.assertEqual(runner.main(["--pilot", "--dry-run", "--output-root", str(storage)]), 1)


class BatchTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.runs = matrix(Path("/bin/false"), self.root, pilot=True)
        self.rrt, self.informed, self.ompl = self.runs[:3]

    def pair(self, run, first=None):
        opts = run["options"]
        ompl = run["planner"] == OMPL
        budget = opts["max_time_ms"]
        elapsed = (first + 2 if ompl and first is not None else budget + 1)
        meta = {k: run[k] for k in (*HEADER[:5], "scene_file")}
        meta.update(opts, max_iterations="", max_collision_checks="", elapsed_ms=elapsed,
                    first_solution_ms="" if first is None else first, stop_reason="time_limit")
        if ompl:
            meta["ompl_seed"] = run["seed"] or 1000003
            if first is not None:
                meta["stop_reason"] = "planner_finished"
        else:
            meta["rewire"] = str(opts["rewire"]).lower()
        path = self.root / run["csv"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.with_suffix(".meta").write_text("".join(f"{k}={v}\n" for k, v in meta.items()))
        grid = set(range(20, budget+1, 20)) if ompl else set()
        with path.open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(HEADER)
            for t in sorted(grid | {elapsed}):
                quality = [12, 1, 0] if first is not None and t >= first else ["inf", "", ""]
                writer.writerow([*(run[k] for k in HEADER[:5]), "" if ompl else 2, t, *quality,
                                 *([15, 6, 100] if elapsed == t else ["", "", ""])])
        return path

    def test_valid_outcomes_and_resume(self):
        for run, first, outcome in ((self.ompl, 10, "solved"), (self.ompl, 2010, "late-solution"),
                                    (self.ompl, None, "no-solution"), (self.rrt, None, "no-solution")):
            self.pair(run, first)
            self.assertEqual(inspect(self.root, run), outcome)
            with patch.object(runner, "execute") as launch:
                runner.batch(self.root, [run], False, -1)
                launch.assert_not_called()

    def test_invalid_csv(self):
        for change in ("header", "seed", "completion", "elapsed", "peak", "missing tick",
                       "replay count", "late finite", "changed cost"):
            with self.subTest(change=change):
                p = self.pair(self.ompl, 35)
                with p.open() as stream:
                    rows = list(csv.reader(stream))
                if change == "header":
                    rows[0].reverse()
                elif change == "seed":
                    rows[1][3] = "3"
                elif change == "completion":
                    rows.insert(2, rows[2])
                elif change == "elapsed":
                    rows[2][6] = "38"
                elif change == "peak":
                    rows[2][-1] = "0"
                elif change == "missing tick":
                    rows.pop()
                elif change == "replay count":
                    rows[1][-2] = "0"
                elif change == "late finite":
                    rows[1][7:10] = ["12", "1", "0"]
                else:
                    rows[-1][7] = "11"
                with p.open("w", newline="") as stream:
                    csv.writer(stream).writerows(rows)
                with self.assertRaises(ValueError):
                    inspect(self.root, self.ompl)

    def test_incomplete_or_wrong_options_fail_before_launch(self):
        p = self.pair(self.ompl, 1)
        meta = p.with_suffix(".meta")
        for change in ("eta=2.0", "ompl_seed=1000003", "max_time_ms=2000"):
            original = meta.read_text()
            meta.write_text(original.replace(change, change+"9"))
            with self.assertRaises(ValueError):
                inspect(self.root, self.ompl)
            meta.write_text(original)
        meta.unlink()
        with patch.object(runner, "execute") as proc, self.assertRaisesRegex(ValueError, "incomplete"):
            runner.batch(self.root, self.runs, False, -1)
        proc.assert_not_called()
        self.assertTrue(p.exists())

    def test_as12_isolation_and_inventory(self):
        run = self.informed
        p = self.pair(run, 1)
        demo = self.root / "as12/c1_b_informed_seed0.csv"
        demo.parent.mkdir()
        p.rename(demo)
        m = p.with_suffix(".meta")
        dm = demo.with_suffix(".meta")
        m.rename(dm)
        dm.write_text(dm.read_text().replace("max_time_ms=2000", "max_time_ms=")
                      .replace("max_iterations=\n", "max_iterations=20000\n"))
        self.assertEqual(inspect(self.root, run), "missing")
        with self.assertRaisesRegex(ValueError, "missing"):
            runner.batch(self.root, [run], True, -1)
        shutil.copyfile(demo, p)
        shutil.copyfile(dm, m)
        with self.assertRaises(ValueError):
            inspect(self.root, run)
        self.pair(run, 1)
        with redirect_stdout(io.StringIO()) as output:
            runner.batch(self.root, [run], True, -1)
        self.assertIn("completed=1 skipped=1 pending=0", output.getvalue())
        self.assertEqual(inspect(self.root, self.runs[3]), "missing")
        self.assertTrue(dm.exists())

    def test_manifest_refuses_orphans_and_changed_context(self):
        manifest = dict(runs=self.runs, provenance={"binary_sha256": "original"})
        p = self.pair(self.rrt)
        with self.assertRaisesRegex(ValueError, "unowned"):
            runner.check_manifest(self.root, manifest, False)
        p.unlink()
        p.with_suffix(".meta").unlink()
        runner.check_manifest(self.root, manifest, False)
        runner.check_manifest(self.root, manifest, True)
        for key in ("source", "environment", "binary_sha256", "configuration_sha256"):
            with self.assertRaisesRegex(ValueError, "incompatible"):
                runner.check_manifest(self.root, dict(manifest, provenance={key: "changed"}), False)

    def test_subprocess_failure_and_interrupt(self):
        run = dict(self.rrt, argv=[sys.executable, "-c",
                                   "import sys; print('test error', file=sys.stderr); sys.exit(3)"])
        with runner.locked(self.root) as fd:
            with self.assertRaisesRegex(ValueError, "exit 3"):
                runner.execute(self.root, run, fd)
            failure = json.loads((self.root / "as13_failures.jsonl").read_text())
            self.assertEqual((failure["exit_code"], failure["stderr"], failure["argv"]),
                             (3, "test error\n", run["argv"]))
            interrupt = dict(run, argv=[sys.executable, "-c",
                             "import os, signal, time; os.kill(os.getppid(), signal.SIGINT); time.sleep(5)"])
            with self.assertRaises(KeyboardInterrupt):
                runner.execute(self.root, interrupt, fd)
        self.assertEqual(inspect(self.root, run), "missing")
        self.assertIn("KeyboardInterrupt", (self.root / "as13_failures.jsonl").read_text())

    def test_failed_child_published_pair_is_not_resumed(self):
        path = self.pair(self.rrt)
        path.rename(path.with_suffix(".pending"))
        run = dict(self.rrt, argv=[sys.executable, "-c",
                   "import os, sys; os.rename(sys.argv[1], sys.argv[2]); sys.exit(4)",
                   str(path.with_suffix(".pending")), str(path)])
        with runner.locked(self.root) as fd, self.assertRaisesRegex(ValueError, "exit 4"):
            runner.execute(self.root, run, fd)
        with self.assertRaisesRegex(ValueError, "failed attempt"):
            runner.batch(self.root, [run], True, -1)
        self.assertTrue(path.exists())

    def test_writer_exclusion(self):
        with runner.locked(self.root):
            with self.assertRaisesRegex(ValueError, "another batch"), runner.locked(self.root):
                self.fail("second writer acquired the lock")
        with runner.locked(self.root):
            pass


if __name__ == "__main__":
    unittest.main()

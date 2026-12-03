"""Tests for AS12 (tree replay + animation).

    python3 -m unittest discover -s analysis/tests -v
"""

import io
import math
import shutil
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ANALYSIS = Path(__file__).resolve().parents[1]
REPO = ANALYSIS.parent
sys.path.insert(0, str(ANALYSIS))

import fake_tree_dump  # noqa: E402
from tree_replay import FormatError, TreeReplay, informed_ellipse, load_scene, parse_dump  # noqa: E402

EXAMPLE_2D = REPO / "tests" / "data" / "example_2d.scene"


class TempDir(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir)

    def write(self, name, text):
        p = self.dir / name
        p.write_text(text)
        return p

    def scene(self, text="dim 2\nbounds 0 0 10 10\nstart 0 0\ngoal 10 0\n"):
        return load_scene(self.write("s.scene", text))


class SceneTest(TempDir):
    def test_example_scene(self):
        s = load_scene(EXAMPLE_2D)
        self.assertEqual((s.dim, s.id), (2, "example_2d"))
        self.assertEqual((s.lo, s.hi), ((0, 0), (100, 100)))
        self.assertEqual((s.start, s.goal), ((5, 5), (95, 95)))
        self.assertEqual(s.boxes[1], ((30, 0), (35, 60)))
        self.assertAlmostEqual(s.c_min, 90 * math.sqrt(2))

    def test_bad_scene_reports_line(self):
        with self.assertRaisesRegex(FormatError, r"s\.scene:2: 'start' expects 2 values"):
            self.scene("dim 2\nstart 1 2 3\n")
        for text in ("dim\n", "dim abc\n", "dim 0\n"):
            with self.subTest(text=text), self.assertRaisesRegex(FormatError, r"s\.scene:1: 'dim'"):
                self.scene(text)


class DumpTest(TempDir):
    def test_parse_events(self):
        ev = parse_dump(self.write("d.tree", "1 add 1 0 5 5\n\n2 rewire 1 0\n2 best 14.5\n"), 2)
        self.assertEqual([e.kind for e in ev], ["add", "rewire", "best"])
        self.assertEqual((ev[0].iter, ev[0].id, ev[0].parent, ev[0].state), (1, 1, 0, (5.0, 5.0)))
        self.assertEqual(ev[2].cost, 14.5)

    def test_bad_dump_reports_line(self):
        cases = {"1 add 1 0 5\n": r"d\.tree:1: 'add' expects 4 values",
                 "1 add 1 0 5 5\n2 jump 1\n": r"d\.tree:2: unknown event 'jump'",
                 "x add 1 0 5 5\n": r"d\.tree:1: cannot parse",
                 "1 best\n": r"d\.tree:1: 'best' expects 1 value",
                 "1 add 1 0 5 nan\n": r"d\.tree:1: 'add' needs finite coordinates",
                 "1 add 1 0 inf 5\n": r"d\.tree:1: 'add' needs finite coordinates"}
        for text, msg in cases.items():
            with self.subTest(text=text), self.assertRaisesRegex(FormatError, msg):
                parse_dump(self.write("d.tree", text), 2)


class ReplayTest(TempDir):
    def replay(self, text, scene=None):
        r = TreeReplay(scene or self.scene())
        for e in parse_dump(self.write("d.tree", text), 2):
            r.apply(e)
        return r

    def test_implicit_root_and_best_path(self):
        c = 2 * math.hypot(5, 5)  # start (0,0) -> (5,5) -> goal (10,0)
        r = self.replay(f"1 add 1 0 5 5\n1 best {c!r}\n")
        self.assertEqual(r.size, 2)
        self.assertEqual(r.best_path, [(0, 0), (5.0, 5.0), (10, 0)])
        self.assertEqual(r.c_best, c)

    def test_explicit_root(self):
        r = self.replay("0 add 0 -1 0 0\n1 add 1 0 5 5\n")
        self.assertEqual((r.size, r.parent), (2, [-1, 0]))

    def test_rewire_changes_costs_and_path(self):
        # 1 at (5,5) under root; 2 at (5,1) under 1; then 2 is rewired directly to the root.
        before = math.hypot(5, 5) + 4 + math.hypot(5, 1)
        after = 2 * math.hypot(5, 1)
        r = self.replay(f"1 add 1 0 5 5\n2 add 2 1 5 1\n2 best {before!r}\n"
                        f"3 rewire 2 0\n3 best {after!r}\n")
        self.assertEqual(r.parent, [-1, 0, 0])
        self.assertAlmostEqual(r.costs()[2], math.hypot(5, 1))
        self.assertEqual(r.best_path, [(0, 0), (5.0, 1.0), (10, 0)])

    def test_unmatched_best_draws_no_path(self):
        r = self.replay("1 add 1 0 5 5\n1 best 99\n")
        self.assertEqual((r.c_best, r.best_path), (99, []))

    def test_inconsistent_dump_reports_line(self):
        one = "1 add 1 0 1 1\n"
        cases = {"1 add 2 0 5 5\n": r":1: expected node id 1",
                 "1 add 1 5 1 1\n": r":1: unknown node id 5",
                 "1 add 1 -1 1 1\n": r":1: unknown node id -1",
                 "1 rewire 9 0\n": r":1: unknown node id 9",
                 one + "2 rewire 1 9\n": r":2: unknown node id 9",
                 one + "2 rewire 0 1\n": r":2: .* creates a cycle",
                 one + "2 add 2 1 2 2\n3 rewire 1 2\n": r":3: .* creates a cycle",
                 "0 add 0 -1 3 3\n": r":1: root must .* equal the scene start",
                 "0 add 0 -1 0 0\n0 add 0 -1 0 0\n": r":2: root must come first",
                 one + "2 add 0 -1 0 0\n": r":2: root must come first",
                 "1 best nan\n": r":1: 'best' needs a finite cost"}
        for text, msg in cases.items():
            with self.subTest(text=text), self.assertRaisesRegex(FormatError, msg):
                self.replay(text)


class EllipseTest(TempDir):
    def test_parameters(self):
        s = self.scene("dim 2\nbounds 0 0 20 20\nstart 0 0\ngoal 6 8\n")  # c_min = 10
        e = informed_ellipse(s, 12.5)
        self.assertEqual(e.center, (3, 4))
        self.assertEqual((e.width, e.height), (12.5, 7.5))  # sqrt(12.5² − 10²) = 7.5
        self.assertAlmostEqual(e.angle_deg, math.degrees(math.atan2(8, 6)))
        self.assertIsNone(informed_ellipse(s, math.inf))
        self.assertEqual(informed_ellipse(s, 9.0).height, 0.0)  # rounding below c_min: no NaN


class FakeDumpTest(TempDir):
    """The fake dump must replay into a valid, collision-free best path."""

    def test_roundtrip_on_example_scene(self):
        s = load_scene(EXAMPLE_2D)
        lines = fake_tree_dump.run(s, informed=True, seed=3, iters=600, eta=10.0)
        r = TreeReplay(s)
        for e in parse_dump(self.write("d.tree", "\n".join(lines) + "\n"), 2):
            r.apply(e)
        self.assertTrue(math.isfinite(r.c_best), "no solution in 600 iterations")
        self.assertGreaterEqual(r.c_best, s.c_min)
        path = r.best_path
        self.assertEqual((path[0], path[-1]), (s.start, s.goal))
        self.assertAlmostEqual(sum(math.dist(a, b) for a, b in zip(path, path[1:])), r.c_best)
        for a, b in zip(path, path[1:]):
            self.assertTrue(fake_tree_dump.segment_valid(s, a, b))

    def test_same_seed_same_dump(self):
        s = load_scene(EXAMPLE_2D)
        self.assertEqual(fake_tree_dump.run(s, True, 5, 200, 10.0), fake_tree_dump.run(s, True, 5, 200, 10.0))

    def test_degenerate_ellipse_terminates(self):
        # start == goal: once a path is found the informed set has zero area.
        s = self.scene("dim 2\nbounds 0 0 10 10\nstart 5 5\ngoal 5 5\n")
        lines = fake_tree_dump.run(s, informed=True, seed=1, iters=50, eta=2.0)
        self.assertTrue(any(" best " in ln for ln in lines))


class OptionsTest(unittest.TestCase):
    def test_rejects_bad_render_options(self):
        import animate

        ok = dict(fps=30, duration=20.0, hold=2.0, size_px=720)
        animate.check_options(**ok)
        bad = {"fps": [0, -1], "duration": [0.0, -1.0, math.nan, math.inf],
               "hold": [-0.5, math.nan, math.inf], "size_px": [1, 0, -4]}
        for key, values in bad.items():
            for v in values:
                with self.subTest(**{key: v}), self.assertRaisesRegex(ValueError, key.split("_")[0]):
                    animate.check_options(**{**ok, key: v})

    def test_cli_reports_bad_option(self):
        import animate

        with self.assertRaises(SystemExit) as cm, \
                unittest.mock.patch("sys.stderr", new_callable=io.StringIO) as err:
            animate.main(["--scene", str(EXAMPLE_2D), "--dump", "x", "--out", "x.mp4", "--fps", "0"])
        self.assertEqual(cm.exception.code, 2)
        self.assertIn("fps must be >= 1", err.getvalue())


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
class RenderTest(TempDir):
    def test_writes_video_and_png(self):
        import animate

        s = load_scene(EXAMPLE_2D)
        dump = self.write("d.tree", "\n".join(fake_tree_dump.run(s, True, 3, 300, 10.0)) + "\n")
        out, png = self.dir / "v.mp4", self.dir / "last.png"
        rc = animate.main(["--scene", str(EXAMPLE_2D), "--dump", str(dump), "--out", str(out),
                           "--duration", "1", "--hold", "0.5", "--fps", "10", "--size", "301",
                           "--png", str(png)])
        self.assertEqual(rc, 0)
        self.assertGreater(out.stat().st_size, 0)
        self.assertGreater(png.stat().st_size, 0)

    def test_rejects_3d(self):
        import animate

        s = load_scene(REPO / "tests" / "data" / "example_3d.scene")
        with self.assertRaisesRegex(ValueError, "2D scenes only"):
            animate.render(s, [], self.dir / "v.mp4")


if __name__ == "__main__":
    unittest.main()

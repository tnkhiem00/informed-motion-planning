#!/usr/bin/env python3
"""Animate tree growth, rewiring, best path and the informed ellipse (AS12, design §I.7).

    python3 analysis/animate.py --scene scenes/test/c1_a.scene --dump c1_a.tree \\
        --out results/videos/c1_a.mp4 --title "Informed RRT* · c1_a · seed 7"

Input: the scene file and the file written by `imp_bench --dump-tree` (2D scenes only).
Output: H.264 .mp4 (needs ffmpeg; plays in browsers, QuickTime, Windows), optionally the
last frame as .png for the report/slides.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.animation import FFMpegWriter  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402
from matplotlib.patches import Ellipse, Rectangle  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tree_replay import Event, Scene, TreeReplay, informed_ellipse, load_scene, parse_dump  # noqa: E402

TREE = "#4c78a8"
REWIRE = "#f58518"
PATH = "#e45756"
ELLIPSE = "#9467bd"
OBSTACLE = "#6b6b6b"


class Frame:
    """Matplotlib artists for one figure; update() redraws from a TreeReplay."""

    def __init__(self, scene: Scene, title: str, size_px: int, show_ellipse: bool):
        self.scene = scene
        self.show_ellipse = show_ellipse
        size_px -= size_px % 2  # H.264 / yuv420p needs even dimensions
        self.fig, ax = plt.subplots(figsize=(size_px / 100, size_px / 100), dpi=100)
        self.ax = ax
        (x0, y0), (x1, y1) = scene.lo, scene.hi
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        if title:
            ax.set_title(title, fontsize=11)
        for lo, hi in scene.boxes:
            ax.add_patch(Rectangle(lo, hi[0] - lo[0], hi[1] - lo[1], color=OBSTACLE, zorder=1))

        self.ellipse = Ellipse((0, 0), 0, 0, fill=True, facecolor=ELLIPSE, alpha=0.08, zorder=0,
                               visible=False)
        self.ellipse_edge = Ellipse((0, 0), 0, 0, fill=False, edgecolor=ELLIPSE, ls="--", lw=1.2,
                                    zorder=4, visible=False)
        ax.add_patch(self.ellipse)
        ax.add_patch(self.ellipse_edge)
        self.tree = LineCollection([], colors=TREE, linewidths=0.6, alpha=0.7, zorder=2)
        self.rewired = LineCollection([], colors=REWIRE, linewidths=1.6, zorder=3)
        ax.add_collection(self.tree)
        ax.add_collection(self.rewired)
        (self.added,) = ax.plot([], [], ".", color=TREE, ms=3, zorder=3)
        (self.path,) = ax.plot([], [], "-", color=PATH, lw=2.5, zorder=5)
        ax.plot(*scene.start, "o", color="#2ca02c", ms=9, zorder=6, clip_on=False)
        ax.plot(*scene.goal, "*", color=PATH, ms=14, zorder=6, clip_on=False)
        # Below the map, so it never hides obstacles or the tree.
        self.info = self.fig.text(0.5, 0.015, "", ha="center", va="bottom", family="monospace",
                                  fontsize=10)
        self.fig.tight_layout(rect=(0, 0.04, 1, 1))

    def update(self, r: TreeReplay, rewired: list[int], added: list[int]) -> None:
        self.tree.set_segments(r.edges())
        self.rewired.set_segments([(r.pos[r.parent[v]], r.pos[v]) for v in rewired])
        self.added.set_data([r.pos[v][0] for v in added], [r.pos[v][1] for v in added])
        self.path.set_data([p[0] for p in r.best_path], [p[1] for p in r.best_path])
        e = informed_ellipse(self.scene, r.c_best) if self.show_ellipse else None
        for patch in (self.ellipse, self.ellipse_edge):
            patch.set_visible(e is not None)
            if e:
                patch.set_center(e.center)
                patch.set_width(e.width)
                patch.set_height(e.height)
                patch.set_angle(e.angle_deg)
        c = f"{r.c_best:8.2f}" if math.isfinite(r.c_best) else "       —"
        self.info.set_text(f"iter {r.iter:>6}   nodes {r.size:>5}   "
                           f"c_best {c}   c_min {self.scene.c_min:.2f}")


def check_options(fps: int, duration: float, hold: float, size_px: int) -> None:
    """Raises ValueError for settings that would crash or miscount frames."""
    if fps < 1:
        raise ValueError(f"fps must be >= 1, got {fps}")
    if not (math.isfinite(duration) and duration > 0):
        raise ValueError(f"duration must be a finite number > 0, got {duration}")
    if not (math.isfinite(hold) and hold >= 0):
        raise ValueError(f"hold must be a finite number >= 0, got {hold}")
    if size_px < 2:
        raise ValueError(f"size must be >= 2 pixels, got {size_px}")


def render(scene: Scene, events: list[Event], out: Path, *, title: str = "", fps: int = 30,
           duration: float = 20.0, hold: float = 2.0, size_px: int = 720,
           show_ellipse: bool = True, png: Path | None = None,
           progress: bool = False, label: str | None = None) -> int:
    """Writes the video; returns the number of frames. `label` names the video in progress output."""
    check_options(fps, duration, hold, size_px)
    if scene.dim != 2:
        raise ValueError(f"animation supports 2D scenes only, got dim {scene.dim}")
    label = label or out.name
    frame = Frame(scene, title, size_px, show_ellipse)
    replay = TreeReplay(scene)
    batch = max(1, math.ceil(len(events) / max(1, round(fps * duration))))
    out.parent.mkdir(parents=True, exist_ok=True)
    writer = FFMpegWriter(fps=fps, codec="libx264", extra_args=["-pix_fmt", "yuv420p"],
                          metadata={"title": title})
    total = math.ceil(max(len(events), 1) / batch) + round(hold * fps)
    frames = 0

    def grab() -> None:
        nonlocal frames
        writer.grab_frame()
        frames += 1
        if progress and (frames % fps == 0 or frames == total):
            print(f"\r{label}: frame {frames}/{total}", end="" if frames < total else "\n",
                  file=sys.stderr, flush=True)

    with writer.saving(frame.fig, str(out), dpi=100):
        for k in range(0, max(len(events), 1), batch):
            rewired, added = [], []
            for e in events[k:k + batch]:
                replay.apply(e)
                if e.kind == "rewire":
                    rewired.append(e.id)
                elif e.kind == "add" and e.id > 0:
                    added.append(e.id)
            frame.update(replay, rewired, added)
            grab()
        frame.update(replay, [], [])  # final state without highlights
        for _ in range(round(hold * fps)):
            grab()
    if png:
        png.parent.mkdir(parents=True, exist_ok=True)
        frame.fig.savefig(png, dpi=150)
    plt.close(frame.fig)
    return frames


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--scene", required=True, type=Path, help=".scene file used for the run")
    p.add_argument("--dump", required=True, type=Path, help="file from imp_bench --dump-tree")
    p.add_argument("--out", required=True, type=Path, help="output .mp4")
    p.add_argument("--title", default="", help='e.g. "Informed RRT* · c1_a · seed 7"')
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--duration", type=float, default=20.0, help="seconds of growth (before hold)")
    p.add_argument("--hold", type=float, default=2.0, help="seconds to hold the last frame")
    p.add_argument("--size", type=int, default=720, help="video width/height in pixels")
    p.add_argument("--no-ellipse", action="store_true", help="hide the informed ellipse")
    p.add_argument("--png", type=Path, help="also save the last frame as an image")
    a = p.parse_args(argv)
    try:
        check_options(a.fps, a.duration, a.hold, a.size)
    except ValueError as e:
        p.error(str(e))

    scene = load_scene(a.scene)
    events = parse_dump(a.dump, scene.dim)
    # Write to a side file first: an interrupted run must not leave a broken .mp4 behind.
    part = a.out.with_name(a.out.stem + ".part" + a.out.suffix)
    try:
        n = render(scene, events, part, title=a.title, fps=a.fps, duration=a.duration, hold=a.hold,
                   size_px=a.size, show_ellipse=not a.no_ellipse, png=a.png, progress=True, label=a.out.name)
    except BaseException as e:
        part.unlink(missing_ok=True)
        # Ctrl+C also stops ffmpeg, so matplotlib raises CalledProcessError on top of it.
        if isinstance(e, KeyboardInterrupt) or isinstance(e.__context__, KeyboardInterrupt):
            print("\ninterrupted, no video written", file=sys.stderr)
            return 130
        raise
    part.replace(a.out)
    print(f"{a.out}: {n} frames, {len(events)} events")
    return 0


if __name__ == "__main__":
    sys.exit(main())

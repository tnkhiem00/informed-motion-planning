#!/usr/bin/env python3
"""Fake `--dump-tree` file for developing and testing AS12 before imp_bench can dump.

Runs a tiny, slow pure-Python RRT* / Informed RRT* on a .scene and writes the events in
the same format as imp_bench's TreeWriter (AS05). Not the real planner (AS06): final
videos must use dumps from imp_bench.

    python3 analysis/fake_tree_dump.py --scene scenes/test/c1_a.scene \\
        --planner informed_rrt_star --seed 7 --iters 3000 --eta 5 --out /tmp/c1_a.tree
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tree_replay import Scene, load_scene  # noqa: E402


def point_valid(s: Scene, x) -> bool:
    if any(not lo <= v <= hi for v, lo, hi in zip(x, s.lo, s.hi)):
        return False
    return not any(all(lo <= v <= hi for v, lo, hi in zip(x, blo, bhi)) for blo, bhi in s.boxes)


def segment_valid(s: Scene, a, b) -> bool:
    """Slab test against every closed box (touching = collision)."""
    for blo, bhi in s.boxes:
        t0, t1 = 0.0, 1.0
        for av, bv, lo, hi in zip(a, b, blo, bhi):
            d = bv - av
            if d == 0.0:
                if not lo <= av <= hi:
                    break
                continue
            ta, tb = (lo - av) / d, (hi - av) / d
            t0, t1 = max(t0, min(ta, tb)), min(t1, max(ta, tb))
            if t0 > t1:
                break
        else:
            return False
    return True


def run(s: Scene, informed: bool, seed: int, iters: int, eta: float,
        goal_bias: float = 0.05, gamma_factor: float = 1.1) -> list[str]:
    rng = random.Random(seed)
    d = s.dim
    vol = math.prod(h - l for l, h in zip(s.lo, s.hi))
    zeta = math.pi ** (d / 2) / math.gamma(d / 2 + 1)
    gamma = gamma_factor * (2 * (1 + 1 / d)) ** (1 / d) * (vol / zeta) ** (1 / d)

    pos, parent, cost, children = [s.start], [-1], [0.0], [[]]
    goal_nodes: list[int] = []
    c_best = math.inf
    out = [f"0 add 0 -1 {' '.join(repr(v) for v in s.start)}"]

    def sample():
        if rng.random() < goal_bias:
            return s.goal
        # Rejection sampling in the bounds; the ellipse can get too thin to hit
        # (c_best -> c_min, start == goal), so give up after a bounded number of tries.
        for _ in range(10_000):
            x = tuple(rng.uniform(l, h) for l, h in zip(s.lo, s.hi))
            if not informed or math.dist(x, s.start) + math.dist(s.goal, x) <= c_best:
                return x
        return s.goal

    for it in range(1, iters + 1):
        x = sample()
        nn = min(range(len(pos)), key=lambda v: math.dist(pos[v], x))
        dist = math.dist(pos[nn], x)
        new = x if dist <= eta else tuple(p + (q - p) * eta / dist for p, q in zip(pos[nn], x))
        if not point_valid(s, new) or not segment_valid(s, pos[nn], new):
            continue
        n = len(pos) + 1
        r = min(gamma * (math.log(n) / n) ** (1 / d), eta)
        near = [v for v in range(len(pos)) if math.dist(pos[v], new) <= r]
        best_p, best_c = nn, cost[nn] + math.dist(pos[nn], new)
        for u in near:
            c = cost[u] + math.dist(pos[u], new)
            if c < best_c and segment_valid(s, pos[u], new):
                best_p, best_c = u, c
        v = len(pos)
        pos.append(new)
        parent.append(best_p)
        cost.append(best_c)
        children.append([])
        children[best_p].append(v)
        out.append(f"{it} add {v} {best_p} {' '.join(repr(c) for c in new)}")
        for u in near:
            c = cost[v] + math.dist(new, pos[u])
            if c < cost[u] and segment_valid(s, new, pos[u]):
                children[parent[u]].remove(u)
                children[v].append(u)
                parent[u] = v
                delta = c - cost[u]
                stack = [u]  # propagate the cost change to the subtree
                while stack:
                    w = stack.pop()
                    cost[w] += delta
                    stack.extend(children[w])
                out.append(f"{it} rewire {u} {v}")
        if math.dist(new, s.goal) <= eta and segment_valid(s, new, s.goal):
            goal_nodes.append(v)
        c = min((cost[g] + math.dist(pos[g], s.goal) for g in goal_nodes), default=math.inf)
        if c < c_best:
            c_best = c
            out.append(f"{it} best {c!r}")
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--scene", required=True, type=Path)
    p.add_argument("--planner", choices=["rrt_star", "informed_rrt_star"], default="informed_rrt_star")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--iters", type=int, default=2000)
    p.add_argument("--eta", type=float, default=5.0)
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args(argv)
    lines = run(load_scene(a.scene), a.planner == "informed_rrt_star", a.seed, a.iters, a.eta)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text("\n".join(lines) + "\n")
    print(f"{a.out}: {len(lines)} events")
    return 0


if __name__ == "__main__":
    sys.exit(main())

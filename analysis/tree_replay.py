"""Read a .scene file and an `imp_bench --dump-tree` file, and replay the tree.

Dump format (one event per line, chronological; design §I.5):

    <iter> add <id> <parent> <x0> ... <x_{D-1}>
    <iter> rewire <id> <new_parent>
    <iter> best <cost>

The root (id 0) may be omitted; it is then the scene's start state. The dump does
not say which node reaches the goal, so the best path is recovered by matching
g(v) + ‖v − goal‖ against the dumped cost (costs are written with 17 digits).

No matplotlib here, so this module is usable from tests and other scripts.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path


class FormatError(ValueError):
    """Bad .scene or dump line; the message starts with "<file>:<line>:"."""


# ----------------------------------------------------------------------------- scene


@dataclass
class Scene:
    dim: int
    lo: tuple[float, ...]
    hi: tuple[float, ...]
    start: tuple[float, ...]
    goal: tuple[float, ...]
    boxes: list[tuple[tuple[float, ...], tuple[float, ...]]] = field(default_factory=list)
    id: str = ""

    @property
    def c_min(self) -> float:
        return math.dist(self.start, self.goal)


def load_scene(path: str | Path) -> Scene:
    """Minimal .scene reader (format §I.3). imp_bench does the strict validation."""
    path = Path(path)
    dim = None
    values: dict[str, tuple[float, ...]] = {}
    boxes = []
    for no, raw in enumerate(path.read_text().splitlines(), 1):
        tokens = raw.split("#", 1)[0].split()
        if not tokens:
            continue
        cmd, args = tokens[0], tokens[1:]
        where = f"{path}:{no}:"
        if cmd == "dim":
            if len(args) != 1 or not args[0].isdecimal() or int(args[0]) < 1:
                raise FormatError(f"{where} 'dim' must be a positive integer")
            dim = int(args[0])
            continue
        if dim is None:
            raise FormatError(f"{where} 'dim' must be the first command")
        try:
            nums = tuple(float(a) for a in args)
        except ValueError as e:
            raise FormatError(f"{where} {e}") from None
        want = 2 * dim if cmd in ("bounds", "box") else dim
        if cmd not in ("bounds", "start", "goal", "box"):
            raise FormatError(f"{where} unknown command '{cmd}'")
        if len(nums) != want:
            raise FormatError(f"{where} '{cmd}' expects {want} values, got {len(nums)}")
        if cmd == "box":
            boxes.append((nums[:dim], nums[dim:]))
        else:
            values[cmd] = nums
    missing = [k for k in ("bounds", "start", "goal") if k not in values]
    if dim is None or missing:
        raise FormatError(f"{path}: missing {missing or ['dim']}")
    b = values["bounds"]
    return Scene(dim, b[:dim], b[dim:], values["start"], values["goal"], boxes, path.stem)


# ----------------------------------------------------------------------------- dump


@dataclass(frozen=True)
class Event:
    iter: int
    kind: str  # "add" | "rewire" | "best"
    id: int = -1
    parent: int = -1
    state: tuple[float, ...] = ()
    cost: float = math.inf
    where: str = ""  # "<file>:<line>:" for error messages


def parse_dump(path: str | Path, dim: int) -> list[Event]:
    path = Path(path)
    events = []
    with path.open() as f:
        for no, raw in enumerate(f, 1):
            tokens = raw.split()
            if not tokens:
                continue
            where = f"{path}:{no}:"
            try:
                it, kind, args = int(tokens[0]), tokens[1], tokens[2:]
                if kind == "add":
                    if len(args) != 2 + dim:
                        raise FormatError(f"{where} 'add' expects {2 + dim} values, got {len(args)}")
                    state = tuple(float(a) for a in args[2:])
                    if not all(math.isfinite(v) for v in state):
                        raise FormatError(f"{where} 'add' needs finite coordinates")
                    events.append(Event(it, kind, int(args[0]), int(args[1]), state, where=where))
                elif kind == "rewire":
                    if len(args) != 2:
                        raise FormatError(f"{where} 'rewire' expects 2 values, got {len(args)}")
                    events.append(Event(it, kind, int(args[0]), int(args[1]), where=where))
                elif kind == "best":
                    if len(args) != 1:
                        raise FormatError(f"{where} 'best' expects 1 value, got {len(args)}")
                    cost = float(args[0])
                    if not math.isfinite(cost):
                        raise FormatError(f"{where} 'best' needs a finite cost")
                    events.append(Event(it, kind, cost=cost, where=where))
                else:
                    raise FormatError(f"{where} unknown event '{kind}'")
            except (ValueError, IndexError) as e:
                if isinstance(e, FormatError):
                    raise
                raise FormatError(f"{where} cannot parse '{raw.strip()}'") from None
    return events


# ----------------------------------------------------------------------------- replay


class TreeReplay:
    """Tree state after applying events one by one."""

    def __init__(self, scene: Scene):
        self.scene = scene
        self.pos: list[tuple[float, ...]] = [scene.start]  # id -> state
        self.parent: list[int] = [-1]
        self.c_best = math.inf
        self.best_path: list[tuple[float, ...]] = []  # start ... goal, empty if none
        self.iter = 0
        self._started = False  # an explicit root is only valid as the very first event

    @property
    def size(self) -> int:
        return len(self.pos)

    def apply(self, e: Event) -> None:
        self.iter = e.iter
        first, self._started = not self._started, True
        if e.kind == "add":
            if e.id == 0 and e.parent == -1:  # explicit root
                if not first or e.state != self.scene.start:
                    raise FormatError(f"{e.where} root must come first and equal the scene start "
                                      "(dump and scene do not match?)")
                return
            if e.id != self.size:
                raise FormatError(f"{e.where} expected node id {self.size}, got {e.id}")
            self._check_id(e, e.parent)
            self.pos.append(e.state)
            self.parent.append(e.parent)
        elif e.kind == "rewire":
            self._check_id(e, e.id)
            self._check_id(e, e.parent)
            u = e.parent  # a node may not become its own ancestor
            while u != -1:
                if u == e.id:
                    raise FormatError(f"{e.where} rewire {e.id} -> {e.parent} creates a cycle")
                u = self.parent[u]
            self.parent[e.id] = e.parent
        elif e.kind == "best":
            self.c_best = e.cost
            self.best_path = self._recover_path(e.cost)

    def _check_id(self, e: Event, v: int) -> None:
        if not 0 <= v < self.size:
            raise FormatError(f"{e.where} unknown node id {v}")

    def costs(self) -> list[float]:
        """g(v) for every node: sum of edge lengths back to the root."""
        g = [math.nan] * len(self.pos)
        g[0] = 0.0
        for v in range(len(self.pos)):
            chain = []
            u = v
            while math.isnan(g[u]):
                chain.append(u)
                u = self.parent[u]
            for w in reversed(chain):
                g[w] = g[self.parent[w]] + math.dist(self.pos[w], self.pos[self.parent[w]])
        return g

    def _recover_path(self, cost: float) -> list[tuple[float, ...]]:
        if not math.isfinite(cost):
            return []
        goal = self.scene.goal
        g = self.costs()
        tol = 1e-9 * max(1.0, cost)
        best_v, best_err = -1, math.inf
        for v, gv in enumerate(g):
            err = abs(gv + math.dist(self.pos[v], goal) - cost)
            if err < best_err:
                best_v, best_err = v, err
        if best_err > tol:
            return []  # not reconstructible (dump inconsistent with scene)
        path = [goal]
        v = best_v
        while v != -1:
            path.append(self.pos[v])
            v = self.parent[v]
        return path[::-1]

    def edges(self) -> list[tuple[tuple[float, ...], tuple[float, ...]]]:
        return [(self.pos[self.parent[v]], self.pos[v]) for v in range(1, len(self.pos))]


@dataclass(frozen=True)
class Ellipse2D:
    """Informed set for 2D drawing (matplotlib.patches.Ellipse arguments)."""

    center: tuple[float, float]
    width: float  # transverse diameter = c_best
    height: float  # conjugate diameter = sqrt(c_best² − c_min²)
    angle_deg: float


def informed_ellipse(scene: Scene, c_best: float) -> Ellipse2D | None:
    if scene.dim != 2 or not math.isfinite(c_best):
        return None
    (sx, sy), (gx, gy) = scene.start, scene.goal
    c = max(c_best, scene.c_min)
    return Ellipse2D(
        center=((sx + gx) / 2, (sy + gy) / 2),
        width=c,
        height=math.sqrt(max(0.0, (c - scene.c_min) * (c + scene.c_min))),
        angle_deg=math.degrees(math.atan2(gy - sy, gx - sx)),
    )

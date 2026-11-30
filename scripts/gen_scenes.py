#!/usr/bin/env python3
import argparse
import random
from itertools import product
from pathlib import Path


SIDE = 100
DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "scenes"


def write_scene(directory, name, start, goal, boxes):
    dim = len(start)
    lines = [
        f"dim {dim}",
        "bounds " + " ".join(map(str, [0] * dim + [SIDE] * dim)),
        "start " + " ".join(map(str, start)),
        "goal " + " ".join(map(str, goal)),
    ]
    lines.extend("box " + " ".join(map(str, lo + hi)) for lo, hi in boxes)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{name}.scene").write_bytes(("\n".join(lines) + "\n").encode("ascii"))


def endpoints(dim):
    return (15,) + (50,) * (dim - 1), (85,) + (50,) * (dim - 1)


def overlaps(a, b):
    return all(
        a_lo <= b_hi and b_lo <= a_hi
        for a_lo, a_hi, b_lo, b_hi in zip(*a, *b)
    )


def box_distance_squared(point, box):
    lo, hi = box
    return sum(max(lower - x, x - upper, 0) ** 2 for x, lower, upper in zip(point, lo, hi))


def cluttered(seed, count):
    if count < 0:
        raise ValueError("Obstacle count must be nonnegative")
    boxes = [((45, 45), (55, 55))][:count]
    if count <= 1:
        return boxes

    rng = random.Random(seed)
    reserved = [((x - 8, y - 8), (x + 8, y + 8)) for x, y in endpoints(2)]
    for _ in range(10000):
        w, h = rng.randint(4, 10), rng.randint(4, 10)
        x, y = rng.randint(3, 97 - w), rng.randint(3, 97 - h)
        box = ((x, y), (x + w, y + h))
        if any(overlaps(box, other) for other in boxes + reserved):
            continue
        boxes.append(box)
        if len(boxes) == count:
            return boxes
    raise RuntimeError(f"Could not place {count} boxes for seed {seed}")


def narrow_passage(width, center):
    lo = center - width // 2
    hi = lo + width
    if not 0 < lo < hi < SIDE:
        raise ValueError("Gap must have positive width and lie inside the wall")
    return [
        ((47, 0), (53, lo)),
        ((47, hi), (53, SIDE)),
    ]


def high_dim(seed, dim):
    rng = random.Random(seed)
    grid, sizes = {
        2: ((4, 4), (10, 10)),
        3: ((4, 2, 2), (16, 25, 25)),
        4: ((2, 2, 2, 2), (25, 25, 40, 40)),
    }[dim]
    cells = tuple(SIDE // n for n in grid)
    central_cell = (grid[0] // 2 - 1,) + (0,) * (dim - 1)
    block_sizes = (5, 20) if dim == 2 else sizes
    block_x = cells[0] * (central_cell[0] + 1) - block_sizes[0] - 2
    block_lo = (block_x,) + tuple(50 - size // 2 for size in block_sizes[1:])
    blocker = (block_lo, tuple(x + size for x, size in zip(block_lo, block_sizes)))
    boxes = [blocker]
    start, goal = endpoints(dim)
    for cell in product(*(range(n) for n in grid)):
        if cell == central_cell:
            continue
        for _ in range(1000):
            lo = tuple(
                rng.randint(i * edge + 2, (i + 1) * edge - size - 2)
                for i, edge, size in zip(cell, cells, sizes)
            )
            box = (lo, tuple(x + size for x, size in zip(lo, sizes)))
            if overlaps(box, blocker):
                continue
            if min(box_distance_squared(start, box), box_distance_squared(goal, box)) < 25:
                continue
            boxes.append(box)
            break
        else:
            raise RuntimeError(f"Could not place obstacle in cell {cell} for seed {seed}")
    return boxes


def generate(output):
    for split, seed, counts, gaps, instances in (
        ("tune", 10400, (50, 65), ((6, 65),), 1),
        ("test", 20400, (45, 60, 75), ((12, 70), (6, 70), (2, 70)), 2),
    ):
        directory = output / split
        suffix = "_tune" if split == "tune" else ""
        for i, count in enumerate(counts):
            name = f"c1_{chr(ord('a') + i)}{suffix}"
            write_scene(directory, name, *endpoints(2), cluttered(seed + i, count))
        for width, center in gaps:
            write_scene(directory, f"c2_w{width:02d}{suffix}", (5, 50), (95, 50),
                        narrow_passage(width, center))
        for dim in (2, 3, 4):
            for i in range(instances):
                name = f"c3_{dim}d_{chr(ord('a') + i)}{suffix}"
                write_scene(directory, name, *endpoints(dim),
                            high_dim(seed + 10 * dim + i, dim))


def main():
    parser = argparse.ArgumentParser(description="Generate the AS04 benchmark scenes.")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUTPUT)
    generate(parser.parse_args().out_dir)


if __name__ == "__main__":
    main()

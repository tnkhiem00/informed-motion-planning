#!/usr/bin/env python3
import argparse
import random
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


def cluttered(seed, count):
    rng = random.Random(seed)
    boxes = [((45, 45), (55, 55))]
    for _ in range(10000):
        w, h = rng.randint(4, 10), rng.randint(4, 10)
        x, y = rng.randint(3, 97 - w), rng.randint(3, 97 - h)
        if any(x <= hi[0] and x + w >= lo[0] and
               y <= hi[1] and y + h >= lo[1] for lo, hi in boxes):
            continue
        boxes.append(((x, y), (x + w, y + h)))
        if len(boxes) == count:
            return boxes
    raise RuntimeError(f"Could not place {count} boxes for seed {seed}")


def narrow_passage(width, center):
    half = width // 2
    return [
        ((47, 0), (53, center - half)),
        ((47, center + half), (53, SIDE)),
    ]


def high_dim(seed, dim):
    rng = random.Random(seed)
    # Each of the 16 disjoint boxes occupies 1% of the domain.
    sizes = {2: (10, 10), 3: (20, 20, 25), 4: (20, 20, 50, 50)}[dim]
    boxes = []
    for x in range(4):
        for y in range(4):
            lo = (
                rng.randint(25 * x + 2, 25 * (x + 1) - 2 - sizes[0]),
                rng.randint(25 * y + 2, 25 * (y + 1) - 2 - sizes[1]),
                *(rng.randint(2, SIDE - 2 - size) for size in sizes[2:]),
            )
            boxes.append((lo, tuple(lower + size for lower, size in zip(lo, sizes))))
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
            write_scene(directory, name, (1, 1), (99, 99), cluttered(seed + i, count))
        for width, center in gaps:
            write_scene(directory, f"c2_w{width:02d}{suffix}", (5, 50), (95, 50),
                        narrow_passage(width, center))
        for dim in (2, 3, 4):
            for i in range(instances):
                name = f"c3_{dim}d_{chr(ord('a') + i)}{suffix}"
                write_scene(directory, name, (1,) * dim, (99,) * dim,
                            high_dim(seed + 10 * dim + i, dim))


def main():
    parser = argparse.ArgumentParser(description="Generate the AS04 benchmark scenes.")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUTPUT)
    generate(parser.parse_args().out_dir)


if __name__ == "__main__":
    main()

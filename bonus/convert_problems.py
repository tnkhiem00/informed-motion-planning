#!/usr/bin/env python3
import argparse
import json
from pathlib import Path
import subprocess

import vamp


ENVIRONMENTS = ("table_pick", "bookshelf_small", "cage")


def row(kind, values):
    return " ".join([kind, *(repr(float(value)) for value in values)])


def convert(problem):
    lines = [
        row("start", problem["start"]),
        row("goal", problem["goals"][0]),
    ]
    for obj in problem["sphere"]:
        lines.append(row("sphere", [*obj["position"], obj["radius"]]))
    for obj in problem["cylinder"]:
        lines.append(row("capsule", [
            *obj["position"], *obj["orientation_euler_xyz"], obj["radius"], obj["length"],
        ]))
    for obj in problem["box"]:
        lines.append(row("box", [
            *obj["position"], *obj["orientation_euler_xyz"], *obj["half_extents"],
        ]))
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Convert the 15 Panda problems for AS20.")
    parser.add_argument("dataset", type=Path, help="Panda problems.json from the VAMP converter")
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent / "problems")
    parser.add_argument("--checker", type=Path, help="Path to the C++ check_problem executable")
    args = parser.parse_args()
    data = json.loads(args.dataset.read_text(encoding="utf-8"))
    if data["robot"] != "panda" or data["joints"] != list(vamp.panda.joint_names()):
        raise ValueError("Expected Panda joint order from VAMP")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for name in ENVIRONMENTS:
        selected = sorted(data["problems"][name], key=lambda problem: problem["index"])[:5]
        if [p["index"] for p in selected] != list(range(1, 6)):
            raise ValueError(f"{name}: expected source indices 1 through 5")
        for problem in selected:
            if not problem["valid"] or len(problem["goals"]) != 1:
                raise ValueError(f"{name}: invalid source problem {problem['index']}")
            path = args.out_dir / f"{name}_{problem['index']:02d}.prob"
            path.write_text(convert(problem), encoding="ascii", newline="\n")
            if args.checker:
                env = vamp.problem_dict_to_vamp(problem)
                start, goal = problem["start"], problem["goals"][0]
                expected = (
                    vamp.panda.validate(start, env, True),
                    vamp.panda.validate(goal, env, True),
                    vamp.panda.validate_motion(start, goal, env, True),
                )
                actual = subprocess.check_output([args.checker.resolve(), path], text=True).split()
                if actual != [str(int(value)) for value in expected] or not all(expected[:2]):
                    raise RuntimeError(f"{path.name}: C++ {actual}, Python {expected}")
                print(path.stem, *actual)


if __name__ == "__main__":
    main()

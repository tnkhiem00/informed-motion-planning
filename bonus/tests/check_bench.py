"""Check AS19's completed-unsolved contract and AORRTC first-solution row."""

import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile


binary = sys.argv[1]


def run(planner, iterations, output=None):
    command = [binary, "--planner", planner, "--seed", "0",
               "--max-iterations", str(iterations)]
    if output is not None:
        command += ["--out", str(output)]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    assert result.returncode == 0, (command, result.returncode, result.stderr)
    return result


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    diagnostic = list(csv.DictReader(io.StringIO(run("vamp_fcit", 1).stdout)))
    assert len(diagnostic) == 1
    assert diagnostic[0]["best_cost"] == "inf", diagnostic
    assert diagnostic[0]["first_solution_ms"] == "", diagnostic

    failed = root / "fcit.csv"
    run("vamp_fcit", 1, failed)
    row = next(csv.DictReader(failed.open(newline="")))
    meta = json.loads((root / "fcit.csv.meta").read_text())
    assert row["best_cost"] == "inf", row
    assert meta["first_solution_ms"] is None and meta["final_cost"] is None, meta
    assert meta["first_solution_iter"] is None, meta

    solved = root / "aorrtc.csv"
    run("vamp_aorrtc", 10000, solved)
    row = next(csv.DictReader(solved.open(newline="")))
    meta = json.loads((root / "aorrtc.csv.meta").read_text())
    profile = next(csv.DictReader((root / "aorrtc.csv.profile.csv").open(newline="")))
    assert float(row["best_cost"]) > 0, row
    assert abs(float(row["elapsed_ms"]) - meta["first_solution_ms"]) < 1e-4, (row, meta)
    assert int(row["iter"]) == meta["first_solution_iter"], (row, meta)
    assert meta["final_elapsed_ms"] >= meta["first_solution_ms"], meta
    if row["collision_checks"]:
        assert 0 < int(row["collision_checks"]) <= int(profile["cc_calls"]), (row, profile)
        assert meta["first_cc_calls"] == int(row["collision_checks"]), (row, meta)
        assert 0 <= meta["first_cc_ms"] <= float(profile["cc_ms"]), (meta, profile)

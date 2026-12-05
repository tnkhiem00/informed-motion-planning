"""Reproduce AS11 tables, figures and Planner Arena data from an AS13 dataset."""
import argparse
from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd

from load import KEY, load
import planner_arena
from plots import plot
from stats import analyze


LATEX_ESCAPE = str.maketrans({
    "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
    "{": r"\{", "}": r"\}", "\\": r"\textbackslash{}",
    "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
})


def write_latex(path, frame):
    alignment = "".join("r" if pd.api.types.is_numeric_dtype(dtype) else "l"
                        for dtype in frame.dtypes)

    def format_cell(value):
        if pd.isna(value):
            return "--"
        if isinstance(value, float):
            return format(value, ".5g")
        return str(value).translate(LATEX_ESCAPE)

    with path.open("w", encoding="utf-8") as stream:
        stream.write(r"\begin{tabular}{" + alignment + "}\n\\hline\n")
        stream.write(" & ".join(map(format_cell, frame.columns)) + " \\\\\n\\hline\n")
        for row in frame.itertuples(index=False, name=None):
            stream.write(" & ".join(map(format_cell, row)) + " \\\\\n")
        stream.write("\\hline\n\\end{tabular}\n")


def main():
    root = Path(__file__).resolve().parents[1] / "results"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=root / "raw")
    parser.add_argument("--optimal", type=Path, default=root / "optimal.csv")
    parser.add_argument("--output", type=Path, default=root)
    args = parser.parse_args()
    try:
        tables, figures = args.output / "tables", args.output / "figures"
        runs, points, timing = load(args.raw, args.optimal)
        summary, tests, curves = analyze(runs, points)
        gap_columns = KEY + ["time_ms", "c_star", "runs", "cost_missing", "gap_median", "gap_q25", "gap_q75"]
        final_gap = curves.loc[np.isfinite(curves.c_star) & curves.c_star.gt(0) & curves.dim.eq(2), gap_columns].groupby(KEY).tail(1)
        tables.mkdir(parents=True, exist_ok=True)
        figures.mkdir(parents=True, exist_ok=True)
        for name, frame in (("summary", summary), ("mann_whitney", tests),
                            ("time_series", curves), ("optimality_gap", final_gap),
                            ("runs", runs)):
            frame.to_csv(tables / f"as11_{name}.csv", index=False, float_format="%.10g")
            if name in {"summary", "mann_whitney", "optimality_gap"}:
                write_latex(tables / f"as11_{name}.tex", frame)
        plot(curves, runs, timing, figures)
        planner_arena.export(args.output / "planner_arena.db", runs, points)
    except (KeyError, OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"AS11: {error}\n")
    print(f"AS11 analyzed {len(runs)} runs. Results in {args.output}")


if __name__ == "__main__":
    main()

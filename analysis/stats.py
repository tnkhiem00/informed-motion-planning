"""Aggregate run outcomes independently within each AS13 configuration."""
from itertools import combinations

import numpy as np
import pandas as pd
from scipy.stats import beta, mannwhitneyu, t

from load import KEY, PATH_QUALITY, RESOURCES


def success_interval(successes, n):
    low = beta.ppf(.025, successes, n - successes + 1) if successes else 0
    high = beta.ppf(.975, successes + 1, n - successes) if successes < n else 1
    return successes / n, low, high


def quartiles(values):
    # Observed quartiles preserve infinite failures without inf-inf arithmetic.
    values = np.sort(values)
    low, high = np.quantile(values, [.25, .75], method="inverted_cdf")
    n = len(values)
    median = values[n // 2 - 1] / 2 + values[n // 2] / 2 if n % 2 == 0 else values[n // 2]
    return median, low, high


def metric(values, name):
    values = np.asarray(values)
    observed = values[~np.isnan(values)]
    median, low, high = quartiles(observed) if len(observed) else (np.nan,) * 3
    return {f"{name}_median": median, f"{name}_q25": low, f"{name}_q75": high}


def analyze(runs, points):
    summaries = []
    for key, group in runs.groupby(KEY):
        n = len(group)
        solved = int(group.solved.sum())
        rate, low, high = success_interval(solved, n)
        costs = group.loc[group.solved & np.isfinite(group.cost), "cost"]
        mean = costs.mean()
        half = t.ppf(.975, len(costs) - 1) * costs.sem() if len(costs) > 1 else np.nan
        quality_and_resources = {
            column: value
            for name in PATH_QUALITY + RESOURCES
            for column, value in metric(group[name], name).items()
        }
        summaries.append(dict(zip(KEY, key), runs=n, solved=solved, success_rate=rate,
                              success_ci_low=low, success_ci_high=high,
                              cost_observed=len(costs), cost_mean=mean,
                              cost_ci_low=mean - half, cost_ci_high=mean + half,
                              **metric(group.cost, "cost"),
                              **metric(group.first_solution_ms, "first_solution_ms"),
                              **quality_and_resources))

    comparisons = []
    runs = runs.assign(configuration=np.where(runs.experiment.eq("main"), runs.planner, runs.experiment))
    runs = runs.assign(family=np.where(runs.experiment.eq("main"), "main", "ablation"))
    for (scene, dim, family), subset in runs.groupby(["scene_id", "dim", "family"]):
        for (a, left), (b, right) in combinations(subset.groupby("configuration"), 2):
            for name in ("cost", "first_solution_ms"):
                x, y = left[name].dropna(), right[name].dropna()
                u, p = (mannwhitneyu(x, y, alternative="two-sided", method="auto")
                        if len(x) and len(y) else (np.nan, np.nan))
                comparisons.append(dict(scene_id=scene, dim=dim, family=family, metric=name,
                                        configuration_a=a, configuration_b=b, n_a=len(x),
                                        n_b=len(y), u=u, p_value=p))

    curves = []
    for key, group in points.groupby(KEY + ["time_ms"]):
        rate, low, high = success_interval(int(group.solved.sum()), len(group))
        curves.append(dict(zip(KEY + ["time_ms"], key), runs=len(group),
                           c_star=group.c_star.iloc[0], success_rate=rate,
                           cost_missing=int(group.cost.isna().sum()),
                           success_ci_low=low, success_ci_high=high, **metric(group.cost, "cost"),
                           **metric(group.gap, "gap")))
    pair_columns = ["scene_id", "dim", "family", "metric", "configuration_a", "configuration_b",
                    "n_a", "n_b", "u", "p_value"]
    return pd.DataFrame(summaries), pd.DataFrame(comparisons, columns=pair_columns), pd.DataFrame(curves)

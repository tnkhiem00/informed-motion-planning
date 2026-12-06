"""Render AS11 figures with the noninteractive Matplotlib backend."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from stats import success_interval


def save(fig, directory, name):
    try:
        fig.savefig(directory / f"{name}.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    finally:
        plt.close(fig)


def curve(ax, frame, label, center, low, high, *, step=False):
    x, y, lower, upper = [frame[column].to_numpy(dtype=float)
                          for column in ("time_ms", center, low, high)]
    line, = ax.plot(x, np.where(np.isfinite(y), y, np.nan), label=label,
                    drawstyle="steps-post" if step else "default")
    valid = np.isfinite(lower) & np.isfinite(upper)
    ax.fill_between(x, lower, upper, where=valid, alpha=.15, color=line.get_color(),
                    step="post" if step else None)


def success_curve(ax, runs, label, end):
    events = np.sort(runs.first_solution_ms.to_numpy())
    times = np.unique(np.r_[0, events[events <= end], end])
    counts = np.searchsorted(events, times, side="right")
    frame = {"time_ms": times}
    rates = np.array([success_interval(count, len(events)) for count in counts])
    for column, values in zip(("success_rate", "success_ci_low", "success_ci_high"), rates.T):
        frame[column] = values
    curve(ax, pd.DataFrame(frame), label, "success_rate", "success_ci_low", "success_ci_high",
          step=True)


def panel(destination, name, scene, data, metrics, runs):
    fig, axes = plt.subplots(1, len(metrics), squeeze=False, figsize=(6 * len(metrics), 4))
    for ax, (center, low, high, ylabel) in zip(axes[0], metrics):
        success = center == "success_rate"
        end = runs.budget_ms.iloc[0]
        if runs.solved.all():
            last_solution = runs.first_solution_ms.max()
            if last_solution > 0:
                end = min(end, last_solution * 1.15)
        for (experiment, planner), group in data.groupby(["experiment", "planner"]):
            label = planner if experiment == "main" else experiment.removeprefix("ablation_")
            if success:
                config = runs.loc[runs.experiment.eq(experiment) & runs.planner.eq(planner)]
                success_curve(ax, config, label, end)
            else:
                curve(ax, group, label, center, low, high)
        ax.set(xlabel="Planning time (ms)", ylabel=ylabel)
        if success:
            ax.set(xlim=(0, end), ylim=(0, 1.03))
        elif not any(np.isfinite(line.get_ydata()).any() for line in ax.lines):
            ax.text(.5, .5, "Median unavailable", ha="center", transform=ax.transAxes)
        if center == "gap_median" and name.endswith("_ablation"):
            ax.set_yscale("symlog", linthresh=1e-4)
        ax.grid(alpha=.2)
        ax.legend(fontsize="small")
    fig.suptitle(scene)
    save(fig, destination, name)


def runtime_plot(timing, destination):
    if timing.empty:
        return
    classes = timing.scene_id.str.split("_").str[0].str.upper()
    groups = timing.groupby(classes)
    fig, axes = plt.subplots(1, groups.ngroups, squeeze=False, figsize=(6 * groups.ngroups, 4.5))
    for ax, (scene_class, data) in zip(axes[0], groups):
        data = data.assign(bin=np.floor(np.log2(data.nodes_expanded)))
        # Keep individual scene curves so larger trees cannot change the
        # mix of scenes represented in a bin.
        for (scene, planner), group in data.groupby(["scene_id", "planner"]):
            median = group.groupby("bin")[["nodes_expanded", "ms_per_iteration"]].median()
            ax.loglog(median.nodes_expanded, median.ms_per_iteration, "o-",
                      markersize=3, label=f"{scene} / {planner}")
        size = np.geomspace(data.nodes_expanded.min(), data.nodes_expanded.max(), 100)
        scale = np.median(data.ms_per_iteration / np.log(data.nodes_expanded))
        ax.loglog(size, scale * np.log(size), "k--", label="Scaled log(n)")
        ax.set(title=scene_class, xlabel="Nodes in tree (n)", ylabel="Planning time per iteration (ms)")
        ax.grid(alpha=.2)
        ax.legend(fontsize="x-small")
    save(fig, destination, "runtime_loglog")


def plot(curves, runs, timing, destination):
    cost = ("cost_median", "cost_q25", "cost_q75", "Path cost (median and IQR)")
    success = ("success_rate", "success_ci_low", "success_ci_high", "Success rate (95% CI)")
    gap = ("gap_median", "gap_q25", "gap_q75", "Relative optimality gap (median and IQR)")
    for scene, data in curves.groupby("scene_id"):
        scene_runs = runs.loc[runs.scene_id.eq(scene)]
        main = data.loc[data.experiment.eq("main")]
        if len(main):
            main_runs = scene_runs.loc[scene_runs.experiment.eq("main")]
            panel(destination, f"{scene}_cost_time", scene, main, [cost], main_runs)
            panel(destination, f"{scene}_success_time", scene, main, [success], main_runs)
            if (main.c_star.gt(0) & np.isfinite(main.c_star)).any():
                panel(destination, f"{scene}_gap", scene, main, [gap], main_runs)
        ablation = data.loc[data.experiment.str.startswith("ablation_")]
        if len(ablation):
            metrics = [cost, success]
            if ablation.gap_median.notna().any():
                metrics.append(gap)
            ablation_runs = scene_runs.loc[scene_runs.experiment.str.startswith("ablation_")]
            panel(destination, f"{scene}_ablation", scene, ablation, metrics, ablation_runs)
    runtime_plot(timing.loc[timing.experiment.eq("main")], destination)

"""Render AS11 figures with the noninteractive Matplotlib backend."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def save(fig, directory, name):
    try:
        fig.savefig(directory / f"{name}.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    finally:
        plt.close(fig)


def curve(ax, frame, label, center, low, high):
    x, y, lower, upper = [frame[column].to_numpy(dtype=float)
                          for column in ("time_ms", center, low, high)]
    line, = ax.plot(x, np.where(np.isfinite(y), y, np.nan), label=label)
    valid = np.isfinite(lower) & np.isfinite(upper)
    ax.fill_between(x, lower, upper, where=valid, alpha=.15, color=line.get_color())


def panel(destination, name, scene, data, metrics):
    fig, axes = plt.subplots(1, len(metrics), squeeze=False, figsize=(6 * len(metrics), 4))
    for ax, (center, low, high, ylabel) in zip(axes[0], metrics):
        for (experiment, planner), group in data.groupby(["experiment", "planner"]):
            label = planner if experiment == "main" else experiment.removeprefix("ablation_")
            curve(ax, group, label, center, low, high)
        ax.set(xlabel="Planning time (ms)", ylabel=ylabel)
        if center == "success_rate":
            ax.set_ylim(0, 1.03)
        elif not any(np.isfinite(line.get_ydata()).any() for line in ax.lines):
            ax.text(.5, .5, "Median is infinite", ha="center", transform=ax.transAxes)
        ax.grid(alpha=.2)
        ax.legend(fontsize="small")
    fig.suptitle(scene)
    save(fig, destination, name)


def runtime_plot(timing, destination):
    if timing.empty:
        return
    fig, ax = plt.subplots(figsize=(7, 4.5))
    # Geometric bins pool observations at comparable tree sizes. Plot each
    # dimension separately to keep differences in collision costs visible.
    timing = timing.assign(bin=np.floor(np.log2(timing.nodes_expanded)))
    for (dim, planner), group in timing.groupby(["dim", "planner"]):
        median = group.groupby("bin")[["nodes_expanded", "ms_per_iteration"]].median()
        ax.loglog(median.nodes_expanded, median.ms_per_iteration, "o-", label=f"{planner}, {dim}D")
    size = np.geomspace(timing.nodes_expanded.min(), timing.nodes_expanded.max(), 100)
    scale = np.median(timing.ms_per_iteration / np.log(timing.nodes_expanded))
    ax.loglog(size, scale * np.log(size), "k--", label="Scaled log(n)")
    ax.set(xlabel="Nodes in tree (n)", ylabel="Planning time per iteration (ms)")
    ax.grid(alpha=.2)
    ax.legend(fontsize="small")
    save(fig, destination, "runtime_loglog")


def plot(curves, timing, destination):
    cost = ("cost_median", "cost_q25", "cost_q75", "Path cost (median and IQR)")
    success = ("success_rate", "success_ci_low", "success_ci_high", "Success rate (95% CI)")
    gap = ("gap_median", "gap_q25", "gap_q75", "Relative optimality gap (median and IQR)")
    for scene, data in curves.groupby("scene_id"):
        main = data.loc[data.experiment.eq("main")]
        if len(main):
            panel(destination, f"{scene}_cost_time", scene, main, [cost])
            panel(destination, f"{scene}_success_time", scene, main, [success])
            if main.gap_median.notna().any():
                panel(destination, f"{scene}_gap", scene, main, [gap])
        ablation = data.loc[data.experiment.str.startswith("ablation_")]
        if len(ablation):
            panel(destination, f"{scene}_ablation", scene, ablation, [cost, success])
    runtime_plot(timing.loc[timing.experiment.eq("main")], destination)

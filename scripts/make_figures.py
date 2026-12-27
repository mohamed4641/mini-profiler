"""Draw the figures of the report (needs matplotlib)."""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from analyze import read_log                          # noqa: E402

BLUE, ORANGE, INK, GRAY, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "text.color": INK,
                     "axes.labelcolor": GRAY, "xtick.color": GRAY, "ytick.color": GRAY,
                     "axes.spines.top": False, "axes.spines.right": False})


def timeline(log, output):
    """Each bar is one call; a function is drawn below its caller."""
    fig, ax = plt.subplots(figsize=(7, 2.5))
    stack = []
    for time, event, function, _ in read_log(log)[0]:
        if event == "Start":
            stack.append((function, time / 1e9))
            continue
        name, start = stack.pop()
        depth, end = len(stack), time / 1e9
        leaf = name in ("cube", "square")
        ax.barh(depth, end - start, left=start, height=0.8, edgecolor="white", linewidth=1.5,
                color=BLUE if leaf else "#d5e5f9")
        ax.text((start + end) / 2, depth, name, ha="center", va="center",
                color="white" if leaf else INK)
    ax.invert_yaxis()
    ax.set_yticks([0, 1, 2], ["level 0", "level 1", "level 2"])
    ax.tick_params(length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xticks(range(9))
    ax.set_xlabel("Time since program start (s)")
    fig.savefig(output, dpi=200, bbox_inches="tight")


def lines(csv_file, x, series, xlabel, ylabel, output):
    with open(csv_file, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    fig, ax = plt.subplots(figsize=(6.2, 3))
    xs = [float(r[x]) for r in rows]
    for (column, label), color in zip(series, (BLUE, ORANGE)):
        ax.plot(xs, [float(r[column]) for r in rows], color=color, linewidth=2,
                marker="o", markersize=6, label=label)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(xs, [f"{int(v):,}" for v in xs])
    ax.minorticks_off()
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}")
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.legend(frameon=False)
    fig.savefig(output, dpi=200, bbox_inches="tight")


if __name__ == "__main__":
    out = Path("results/figures")
    out.mkdir(parents=True, exist_ok=True)
    timeline("results/lecture_example/event_log.txt", out / "timeline.png")
    lines("results/evaluation/overhead.csv", "loop_iterations",
          [("plain_ns", "without profiler"), ("paths_log_ns", "with profiler (paths + log)")],
          "Loop iterations inside the called function", "Time per call (ns)", out / "overhead.png")
    lines("results/evaluation/sorting.csv", "numbers",
          [("bubble_sort_ms", "bubble_sort"), ("shell_sort_ms", "shell_sort")],
          "How many numbers were sorted", "Inclusive time (ms)", out / "sorting.png")
    print(f"Figures are in {out}")

#!/usr/bin/env python
"""Figure 2b with 95% study-level bootstrap CIs.

Methods drawn: all of C.METHODS, or the comma-separated keys in env FIG_METHODS
(e.g. FIG_METHODS=expert_0.5,trapiche_taxo,trapiche_full). Output folder: OUT/figures,
or OUT/<FIG_SUBDIR> if set. The first method drawn takes the lightest grey.

Style follows 02.2_FIGURE_2.ipynb: cell 56 (bars, Greys palette, dashed y grid) and
cell 80 (PR curves, F iso-lines, cumulative-max precision, extreme points added,
methods with coverage < 0.3 at a threshold dropped, Greys colours).

Run from the repo root after 02_bootstrap.py. Writes to
benchmark/expert_bootstrap_2026-12-08/figures/ as PDF and PNG (300 dpi):
    Figure_2b_left_pair_metrics_ci, Figure_2b_right_cafa_pr_ci, Figure_2b_ci (both panels)
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

C.ensure_hash_seed()

OUT = C.OUT
FIG = OUT / os.environ.get("FIG_SUBDIR", "figures")
FIG.mkdir(exist_ok=True)

ORDER = os.environ["FIG_METHODS"].split(",") if os.environ.get("FIG_METHODS") else list(C.METHODS)
assert all(m in C.METHODS for m in ORDER), ORDER
# Greys palette with four shades, as in the notebook.
greys = sns.color_palette("Greys", n_colors=4)
COLORS = {"onn4mst_0.5": greys[0], "trapiche_taxo": greys[1], "trapiche_full": greys[2]}
EXPERT_COLOR = "#4a7fa8"  # muted blue
COLORS.update({m: EXPERT_COLOR for m in C.METHODS if m.startswith("expert")})
if "onn4mst_0.5" not in ORDER:  # EXPERT replaces ONN4MST: same grey, same slot
    COLORS.update({m: greys[0] for m in ORDER if m.startswith("expert")})
LABELS = dict(C.METHODS)

pair_ci = pd.read_csv(OUT / "pair_metrics_ci.csv")
cafa_ci = pd.read_csv(OUT / "cafa_metrics_ci.csv")
npz = np.load(OUT / "intermediate" / "cafa_per_sample.npz")

plt.rcParams.update({
    'font.size': 20, 'font.family': 'DejaVu Sans', 'axes.labelsize': 22, 'axes.titlesize': 24,
    'xtick.labelsize': 18, 'ytick.labelsize': 18, 'legend.fontsize': 14, 'lines.linewidth': 3,
    'axes.linewidth': 1.5, 'pdf.fonttype': 42, 'ps.fonttype': 42,
})
sns.set_style("white", {'axes.edgecolor': '0', 'axes.linewidth': 1.2})


def left_panel(ax):
    metrics = [("precision", "Precision"), ("recall", "Recall"), ("f1", "F1-score")]
    n = len(ORDER)
    width = 0.8 / n
    ax.set_axisbelow(True)
    ax.grid(axis='y', linestyle='--', alpha=0.7, zorder=0)
    for i, m in enumerate(ORDER):
        sub = pair_ci[pair_ci.method == m].set_index("metric")
        x = np.arange(len(metrics)) + (i - (n - 1) / 2) * width
        y = [sub.loc[k, "point"] for k, _ in metrics]
        lo = [sub.loc[k, "point"] - sub.loc[k, "ci_low"] for k, _ in metrics]
        hi = [sub.loc[k, "ci_high"] - sub.loc[k, "point"] for k, _ in metrics]
        ax.bar(x, y, width, color=COLORS[m], edgecolor="0.25", linewidth=0.8,
               label=LABELS[m], zorder=2)
        ax.errorbar(x, y, yerr=[lo, hi], fmt="none", ecolor="black", elinewidth=1.5,
                    capsize=4, zorder=3)
    ax.set_xticks(range(len(metrics)), [lab for _, lab in metrics])
    ax.set_ylim(0, 1)
    ax.set_xlabel("Metric")
    ax.set_ylabel("Score")
    ax.set_title("Biome-pair macro metrics", weight='bold', pad=12)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False)


def pr_curve(m):
    """Cell 74/75 logic on the full-data curve."""
    pr, rc, f, cov = C.cafa_curve(npz[f"{m}__has"], npz[f"{m}__prec"], npz[f"{m}__rec"])
    d = pd.DataFrame({"tau": C.TAU, "pr": pr, "rc": rc, "f": f, "cov": cov})
    d = d[d["cov"] > 0]           # cafa_eval drops zero-coverage rows
    d = d[d["cov"] >= 0.3]        # coverage_threshold = 0.3
    d["pr"] = d["pr"].cummax()    # cumulate = True
    d = pd.concat([pd.DataFrame({"tau": [0], "rc": [1], "pr": [0]}), d,
                   pd.DataFrame({"tau": [1.1], "rc": [0], "pr": [1]})], ignore_index=True)
    return d


def right_panel(ax):
    x = np.linspace(0.01, 1, 500)
    X, Y = np.meshgrid(x, x)
    Z = 2 * X * Y / (X + Y)
    CS = ax.contour(X, Y, Z, np.arange(0.1, 1.0, 0.1), colors='gray', linewidths=1, alpha=0.7)
    clabels = ax.clabel(CS, fmt='%.1f', fontsize=14, colors='gray', inline=False,
                        rightside_up=True)
    for txt, val in zip(clabels, np.arange(0.1, 1.0, 0.1)):
        txt.set_position((val + 0.007, val + 0.007))
        txt.set_rotation(-45)
        txt.set_verticalalignment('bottom')
        if abs(val - 0.8) < 1e-9:  # would sit on top of the Fmax markers
            txt.set_visible(False)
    ranked = sorted(ORDER, key=lambda m: -cafa_ci[(cafa_ci.method == m) &
                                                  (cafa_ci.metric == "fmax")].point.iloc[0])
    for i, m in enumerate(ranked):
        d = pr_curve(m)
        s = cafa_ci[cafa_ci.method == m].set_index("metric")
        color = COLORS[m]
        lab = (f"{LABELS[m]}: Fmax {s.loc['fmax', 'point']:.2f} "
               f"(95% CI {s.loc['fmax', 'ci_low']:.2f}–{s.loc['fmax', 'ci_high']:.2f})")
        ax.plot(d.rc, d.pr, color=color, lw=3, label=lab, zorder=500 - i)
        px, py = s.loc["recall", "point"], s.loc["precision", "point"]
        ax.errorbar(px, py,
                    xerr=[[px - s.loc["recall", "ci_low"]], [s.loc["recall", "ci_high"] - px]],
                    yerr=[[py - s.loc["precision", "ci_low"]], [s.loc["precision", "ci_high"] - py]],
                    fmt="o", ms=11, color=color, mec="black", ecolor="black", elinewidth=1.5,
                    capsize=4, zorder=1000 - i)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title("CAFA evaluation", weight='bold', pad=12)
    # legend outside the axes, below, as in the left panel
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=1, frameon=False)


def save(fig, stem):
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"{stem}.{ext}", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    fig, ax = plt.subplots(figsize=(9, 8))
    left_panel(ax)
    save(fig, "Figure_2b_left_pair_metrics_ci")
    fig, ax = plt.subplots(figsize=(9, 8))
    right_panel(ax)
    save(fig, "Figure_2b_right_cafa_pr_ci")
    fig, axes = plt.subplots(1, 2, figsize=(18, 8))
    left_panel(axes[0])
    right_panel(axes[1])
    save(fig, "Figure_2b_ci")
    print("figures written to", FIG)

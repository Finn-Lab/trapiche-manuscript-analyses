#!/usr/bin/env python
"""Figure 2 as one figure: (a) confusion matrices of Trapiche taxonomy only and taxonomy + text,
(b) biome-pair macro metrics and CAFA precision-recall with 95% study-level bootstrap CIs.

Panel (b) uses the drawing functions of 04_figures.py; panel (a) uses the matrices of
expert/06_confusion_matrices.py (row-normalised, viridis, sorted ground-truth pairs).
Both rows share the same columns so the panels line up.

Run from the repo root after 02_bootstrap.py, with the environment of run_figures_expert.sbatch:
    PYTHONHASHSEED=0 BENCH_ANALYSIS=four_methods EXPERT_KEY=expert_0.5 FIG_SUBDIR=figures_manuscript \\
    FIG_METHODS=expert_0.5,trapiche_taxo,trapiche_full python benchmark/expert_bootstrap_2026-12-08/scripts/05_figure2.py
Writes <OUT>/<FIG_SUBDIR>/Figure_2.{pdf,png}.
"""
import importlib.util
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import confusion_matrix

spec = importlib.util.spec_from_file_location("fig2b", Path(__file__).with_name("04_figures.py"))
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)

df = pd.read_csv(F.OUT / "intermediate" / "pair_eval_table.tsv", sep="\t")
labels = sorted(set(df.y_true))


def matrix(key):
    cm = confusion_matrix(df.y_true, df[key], labels=labels).astype(float)
    return cm / cm.sum(axis=1, keepdims=True)


W, H = 20, 16.5  # inches
fig = plt.figure(figsize=(W, H))
# shared columns (figure fractions): left margin holds the biome labels and the panel (b) legend
COLS = [(0.30, 0.59), (0.66, 0.95)]
side = (COLS[0][1] - COLS[0][0]) * W / H  # square panels: height (fraction of H) = width
BOT = (0.08, 0.08 + side)
TOP = (BOT[1] + 0.125, BOT[1] + 0.125 + side)
cax = fig.add_axes([0.962, TOP[0], 0.012, TOP[1] - TOP[0]])
for j, (key, title) in enumerate([("trapiche_taxo", "Taxonomy"), ("trapiche_full", "Text + Taxonomy")]):
    x0, x1 = COLS[j]
    ax = fig.add_axes([x0, TOP[0], x1 - x0, TOP[1] - TOP[0]])
    im = ax.imshow(matrix(key), cmap="viridis", vmin=0, vmax=1, aspect="equal", interpolation="nearest")
    ax.set_xticks(range(len(labels)), [""] * len(labels))
    ax.set_yticks(range(len(labels)), labels if j == 0 else [""] * len(labels), fontsize=16)
    ax.set_xticks([i - 0.5 for i in range(1, len(labels))], minor=True)
    ax.set_yticks([i - 0.5 for i in range(1, len(labels))], minor=True)
    ax.grid(which="minor", color="white", alpha=0.25, linewidth=0.6)
    ax.tick_params(which="minor", length=0)
    ax.set_title(title, weight="bold", pad=12)
    ax.set_xlabel("Predicted label", weight="bold")
    ax.set_ylabel("True label", weight="bold", labelpad=10 if j else 6)
    for s in ax.spines.values():
        s.set_visible(False)
fig.colorbar(im, cax=cax)
cax.tick_params(labelsize=18)

axl = fig.add_axes([COLS[0][0], BOT[0], COLS[0][1] - COLS[0][0], BOT[1] - BOT[0]])
axr = fig.add_axes([COLS[1][0], BOT[0], COLS[1][1] - COLS[1][0], BOT[1] - BOT[0]])
F.left_panel(axl)
F.right_panel(axr)
axl.set_xlabel("Metric", weight="bold"); axl.set_ylabel("Score", weight="bold")
axr.set_xlabel("Recall", weight="bold"); axr.set_ylabel("Precision", weight="bold")
axl.set_title("Pair-based metrics", weight="bold", pad=12)
axl.get_legend().remove()  # one method legend, in the left margin, as in the original layout
axr.get_legend().remove()  # Fmax and CIs are given in the legend text and Supplementary Table 2
h, lab = axl.get_legend_handles_labels()
fig.legend(h, lab, loc="lower right", bbox_to_anchor=(COLS[0][0] - 0.05, BOT[0]), frameon=False,
           fontsize=17, handlelength=1.6)
fig.text(0.01, TOP[1] + 0.04, "a", fontsize=34, weight="bold")
fig.text(0.01, BOT[1] + 0.06, "b", fontsize=34, weight="bold")
for ext in ("pdf", "png"):
    fig.savefig(F.FIG / f"Figure_2.{ext}", dpi=300)
print("written", F.FIG / "Figure_2.pdf")

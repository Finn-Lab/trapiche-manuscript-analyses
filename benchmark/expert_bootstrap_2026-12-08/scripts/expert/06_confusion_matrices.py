#!/usr/bin/env python
"""EXPERT confusion matrix in the style of Supplementary Figure 4 (ONN4MST).

plot_confusion_heatmap is the notebook's (cell 50): row-normalised, viridis,
labels = sorted ground-truth pairs (same biome order rule), 9 x 7.5 in.
Option `hide_x` removes the x tick labels, as described for the manuscript figure.
Uses the four-method pair-evaluation table (run 01_point_estimates.py with
BENCH_ANALYSIS=four_methods first). Also draws ONN4MST (0.5) on the same samples.
With BENCH_ANALYSIS=original, draws only ONN4MST on the 4,468-sample set into figures/.
FIG_SUBDIR (default figures) sets the output folder; WITH_TRAPICHE=1 adds the two
Trapiche matrices (Figure 2a).
Writes four_methods/figures/SuppFig4_style_{expert,onn4mst}_confusion_matrix[_xlabels].{pdf,png}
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
from sklearn.metrics import confusion_matrix  # noqa: E402

os.environ.setdefault("BENCH_ANALYSIS", "four_methods")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as C  # noqa: E402

C.ensure_hash_seed()
FIG = C.OUT / os.environ.get("FIG_SUBDIR", "figures")
FIG.mkdir(parents=True, exist_ok=True)
df = pd.read_csv(C.OUT / "intermediate" / "pair_eval_table.tsv", sep="\t")


def plot_confusion_heatmap(y_true, y_pred, title, true_labels, pred_labels, stem, hide_x):
    """Notebook cell 50, plus optional hidden x tick labels and PNG output."""
    cm = confusion_matrix(y_true, y_pred, labels=pred_labels)
    cm = cm.astype("float") / cm.sum(axis=1, keepdims=True)
    cm = cm[[pred_labels.index(lbl) for lbl in true_labels], :]
    df_cm = pd.DataFrame(cm, index=true_labels, columns=pred_labels)
    plt.figure(figsize=(9, 7.5))
    sns.heatmap(df_cm, annot=False, fmt=".2f", cmap="viridis", cbar_kws={'label': 'Proportion'})
    plt.title(title, fontsize=14, weight='bold', pad=12)
    plt.ylabel("True Label", fontsize=12)
    plt.xlabel("Predicted Label", fontsize=12)
    if hide_x:
        plt.xticks([], [])
    else:
        plt.xticks(rotation=60, ha='right', fontsize=13)
    plt.yticks(rotation=0, fontsize=13)
    plt.tight_layout()
    for ext in ("pdf", "png"):
        plt.savefig(FIG / f"{stem}.{ext}", dpi=300)
    plt.close()


y_true = df.y_true.tolist()
labels = sorted(set(y_true))
PANELS = [(getattr(C, "EXPERT_KEY", "expert_0.5"), "EXPERT", "SuppFig4_style_expert"),
          ("onn4mst_0.5", "ONN4MST 0.5", "SuppFig4_style_onn4mst_0.5")]
if os.environ.get("WITH_TRAPICHE"):  # Figure 2a panels on the same samples
    PANELS += [("trapiche_taxo", "Trapiche (taxonomy only)", "Figure_2a_left_trapiche_taxo"),
               ("trapiche_full", "Trapiche (taxonomy + text)", "Figure_2a_right_trapiche_full")]
for key, name, stem in PANELS:
    if key not in df:  # original 3-method analysis has no EXPERT column
        continue
    for hide_x, suffix in [(True, ""), (False, "_xlabels")]:
        plot_confusion_heatmap(y_true, df[key].tolist(), f"{name} Prediction Confusion Matrix",
                               labels, labels, f"{stem}_confusion_matrix{suffix}", hide_x)
print("written to", FIG)

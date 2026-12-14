#!/usr/bin/env python
"""Figure 3a with consistent cnidaria handling in the per-term F1.

02.3_FIGURE_3_v1.1.3.ipynb maps root:host_associated:invertebrates:cnidaria to
root:host_associated:cnidaria in the predictions (gold4, CNIDARIA_FIX) but not in the curated
labels, so a curated cnidaria sample predicted as cnidaria counts as a false positive and a
false negative. Here the same mapping is applied to the curated labels too. Nothing else changes:
same samples, same metric (notebook cell 11), same plot (cell 15).

The script first recomputes the notebook's table without the fix and stops unless it matches
MATERIAL/SUPPLEMENTARY_MATERIAL/Figure_3a_sunburst_nodes_v1.1.3.tsv exactly.

Run from the repo root:
    python TOOLS/AD_HOC/15_figure3a_cnidaria_fix.py <trapiche_v1.1.3_mgnify_all_results_slim.ndjson.gz>
Needs plotly 5 and kaleido 0.2.1 (the versions that wrote the v1.1.3 figure).
Writes (suffix _cnidaria_fix; existing files are not touched):
    MATERIAL/SUPPLEMENTARY_MATERIAL/Figure_3a_sunburst_nodes_v1.1.3_cnidaria_fix.tsv
    MATERIAL/SUPPLEMENTARY_MATERIAL/CONFIDENT_CURATION_TSV_v1.1.3_cnidaria_fix.tsv
    MATERIAL/IMAGES/Figure_3a_curation_f1score_sunburst_v1.1.3_cnidaria_fix.{pdf,png}
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import plotly.graph_objects as go

SLIM = Path(sys.argv[1])
SUP = Path("MATERIAL/SUPPLEMENTARY_MATERIAL")
IMG = Path("MATERIAL/IMAGES")
SUFFIX = "_v1.1.3_cnidaria_fix"
CNIDARIA_FIX = ("root:host_associated:invertebrates:cnidaria", "root:host_associated:cnidaria")


def gold4(term):
    """Notebook gold4 (amend=False): lower case, 4 levels, '_' for spaces and hyphens, cnidaria fix."""
    if not term:
        return None
    t = ":".join(term.lower().split(":")[:4]).replace(" ", "_").replace("-", "_")
    return t.replace(*CNIDARIA_FIX)


def per_term_f1(truths, preds):
    """Notebook cell 11, unchanged."""
    precision_dict, recall_dict = {}, {}
    for true, pred in zip(truths, preds):
        _true = true.split(":")
        _pred = pred.split(":")
        for i in range(1, len(_pred) + 1):
            term = ":".join(_pred[:i])
            precision_dict.setdefault(term, [0, 0])
            precision_dict[term][0 if term in true else 1] += 1
        for i in range(1, len(_true) + 1):
            term = ":".join(_true[:i])
            recall_dict.setdefault(term, [0, 0])
            recall_dict[term][0 if term in pred else 1] += 1
    scores = {}
    for term in set(precision_dict) | set(recall_dict):
        tp, fp = precision_dict.get(term, [0, 0])
        fn = recall_dict.get(term, [0, 0])[1]
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall > 0 else 0
        scores[term] = {"f1score": f1, "precision": precision, "recall": recall, "tp": tp, "fp": fp, "fn": fn}
    return scores


def build_hierarchy(lineages):
    """Notebook cell 5 (without scores): sunburst nodes with descendant-inclusive counts."""
    records = []
    for lineage in lineages:
        parts = lineage.split(":")
        for i in range(len(parts)):
            records.append((":".join(parts[:i + 1]), ":".join(parts[:i]) if i > 0 else ""))
    df_h = pd.DataFrame(records, columns=["id", "parent"]).drop_duplicates().reset_index(drop=True)
    total = defaultdict(int)
    for lineage, c in Counter(lineages).items():
        parts = lineage.split(":")
        for i in range(len(parts)):
            total[":".join(parts[:i + 1])] += c
    df_h["value"] = df_h["id"].map(total).fillna(0)
    df_h["label"] = df_h["id"].apply(lambda x: x.split(":")[-1].capitalize().replace("_", " "))
    return df_h


def plotly_colorscale(name):
    cmap = matplotlib.colormaps[name].resampled(256)
    return [[i / 255, f"rgba({int(r*255)},{int(g*255)},{int(b*255)},{a})"]
            for i, (r, g, b, a) in enumerate(cmap(np.linspace(0, 1, 256)))]


def node_table(shallow_predictions, scores):
    df = build_hierarchy(shallow_predictions)
    df["f1"] = df["id"].map({k: float(v["f1score"]) for k, v in scores.items()})
    df["value_fraction"] = df["value"] / len(shallow_predictions)
    for k in ("precision", "recall", "tp", "fp", "fn"):
        df[k] = df["id"].map(lambda x, k=k: scores.get(x, {}).get(k, np.nan))
    return df


# inputs, as in notebook cells 7, 9 and 14
mgnify = pd.read_json(SLIM, lines=True)
depth = mgnify.project_biome.str.split(":").str.len()
gold_term = mgnify.final_selected_prediction_GOLD.map(lambda p: next(iter(p)) if p else None)
shallow_predictions = gold_term[depth < 3].map(gold4).dropna().tolist()
cur = pd.read_csv(SUP / "CONFIDENT_CURATION_TSV_v1.1.3.tsv", sep="\t")
assert len(shallow_predictions) == 21990 and len(cur) == 267

# 1. without the fix: must reproduce the notebook's table
old = node_table(shallow_predictions, per_term_f1(cur.confident_curation, cur.trapiche_normalized_prediction))
ref = pd.read_csv(SUP / "Figure_3a_sunburst_nodes_v1.1.3.tsv", sep="\t").set_index("id").loc[old.id]
assert (ref.value.values == old.value.values).all()
for col in ("f1", "precision", "recall"):
    a, b = ref[col].values.astype(float), old[col].values.astype(float)
    assert np.array_equal(np.isnan(a), np.isnan(b)) and np.allclose(a[~np.isnan(a)], b[~np.isnan(b)], atol=1e-12), col
print("without the fix: matches Figure_3a_sunburst_nodes_v1.1.3.tsv")

# 2. with the fix on the curated labels
cur["confident_curation_cnidaria_fix"] = cur.confident_curation.str.replace(*CNIDARIA_FIX, regex=False)
print("curated labels changed:", (cur.confident_curation_cnidaria_fix != cur.confident_curation).sum())
cur.to_csv(SUP / f"CONFIDENT_CURATION_TSV{SUFFIX}.tsv", sep="\t", index=False)
df = node_table(shallow_predictions, per_term_f1(cur.confident_curation_cnidaria_fix, cur.trapiche_normalized_prediction))
df["f1_before_fix"] = df["id"].map(old.set_index("id").f1)
df["id_length"] = df["id"].str.count(":") + 1
changed = df[~np.isclose(df.f1.fillna(-1), df.f1_before_fix.fillna(-1))]
print("terms whose F1 changed:\n", changed[["id", "f1_before_fix", "f1", "tp", "fp", "fn"]].to_string(index=False))
df.to_csv(SUP / f"Figure_3a_sunburst_nodes{SUFFIX}.tsv", sep="\t", index=False)

# 3. plot: notebook cell 15, unchanged
f1_min, f1_max = np.nanmin(df["f1"]), np.nanmax(df["f1"])
sentinel = f1_min - (f1_max - f1_min) * 0.1
df["f1_plot"] = df["f1"].fillna(sentinel)
fig = go.Figure(go.Sunburst(
    ids=df["id"], labels=df["label"], parents=df["parent"], values=df["value"], branchvalues="total",
    marker=dict(colors=df["f1_plot"], colorscale=plotly_colorscale("viridis"), cmin=0, cmax=f1_max,
                colorbar=dict(title="F1 score",
                              tickvals=[round(f1_min, 2), round((f1_min + f1_max) / 2, 2), round(f1_max, 2)],
                              ticks="outside", ticklen=5, len=0.75, yanchor="middle", y=0.5)),
    hovertemplate="<b>%{id}</b><br>Samples=%{value}<br>F1=%{color:.2f}<extra></extra>",
))
fig.update_layout(title=f"Ontology Term Distribution (with F1 Score Coloring)<br>(n={len(shallow_predictions)} samples)",
                  uniformtext=dict(minsize=15, mode="hide"), margin=dict(t=60, l=0, r=0, b=0), width=900, height=700)
out = IMG / f"Figure_3a_curation_f1score_sunburst{SUFFIX}.pdf"
fig.write_image(out)
fig.write_image(out.with_suffix(".png"), scale=2)
print("written", out, out.with_suffix(".png"))

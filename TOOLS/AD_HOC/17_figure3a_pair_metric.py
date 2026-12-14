#!/usr/bin/env python
"""Figure 3a variant: the Figure 2b pair-based metric on the curated re-annotation set.

Panel a of script 16 counts a call as correct when its first k GOLD levels match the curated label.
This script scores the same 267 curated samples with the metric of Figure 2b (left panel), so that
Figures 2 and 3 use one metric:
  - lineages in the amended ontology are collapsed to an Ecosystem Category:Ecosystem Type pair
    (common.get_matching_minimal_info_terms, verbatim from 02.2_FIGURE_2.ipynb cell 44);
  - samples whose ground truth collapses to "Partial" are dropped (cells 45-47);
  - macro precision and recall over the ground-truth pairs, F1 = harmonic mean of the two
    (common.pair_macro, cell 55); PYTHONHASHSEED=0 as in Figure 2.
As the score threshold rises, calls below it become "No call": they lower recall and leave
precision unaffected, which gives a precision-recall curve drawn like Figure 2b (right panel),
with F1 iso-lines.

Inputs:
  - predictions: final_selected_prediction (amended ontology) of the v1.1.3 run, same record per
    curated sample as script 16 (preferring the curated study, notebook 02.3 cell 9);
  - curated labels: curated_biome_trimmed_4_levels (GOLD, cnidaria fix as in script 16), mapped to
    the amended ontology with DATA/trapiche_ontology_hierarchy.json ("gold" map, normalised as in
    02.2_FIGURE_2.ipynb cell 14), the map Figure 2 used for EXPERT's GOLD predictions.
Bootstrap: 1,000 study-level replicates, same seed and studies as script 16.

    python TOOLS/AD_HOC/17_figure3a_pair_metric.py <bundle dir>     (from the repo root)
Writes MATERIAL/IMAGES/Figure_3a_pair_metric_v1.1.3_conf0.01.{pdf,png} and
MATERIAL/SUPPLEMENTARY_MATERIAL/Figure_3a_pair_metric_v1.1.3_conf0.01.tsv
"""
import json
import sys
import warnings
from pathlib import Path

sys.path.insert(0, "benchmark/expert_bootstrap_2026-12-08/scripts")
import common as C  # noqa: E402  (Figure 2 metric code)

C.ensure_hash_seed()  # re-executes with PYTHONHASHSEED=0, as for Figure 2

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
BUNDLE = Path(sys.argv[1])
SUP = Path("MATERIAL/SUPPLEMENTARY_MATERIAL")
IMG = Path("MATERIAL/IMAGES")
TAU = 0.01
N_BOOT, SEED = 1000, 20261209
SUFFIX = "_v1.1.3_conf0.01"
CNIDARIA_FIX = ("root:host_associated:invertebrates:cnidaria", "root:host_associated:cnidaria")
TAUS = np.r_[-np.inf, 10 ** np.linspace(-12, 0, 121)]
NO_CALL = "No call"
BLUE = "#4a7fa8"
plt.rcParams.update({
    "font.size": 20, "font.family": "DejaVu Sans", "axes.labelsize": 22, "axes.titlesize": 24,
    "xtick.labelsize": 18, "ytick.labelsize": 18, "legend.fontsize": 16, "lines.linewidth": 3,
    "axes.linewidth": 1.5, "pdf.fonttype": 42, "ps.fonttype": 42,
    "axes.spines.top": False, "axes.spines.right": False,
})


def norm(t):
    """02.2_FIGURE_2.ipynb normalise_trapiche_term."""
    return t.lower().replace(" ", "_").replace("-", "_")


def gold4(t):
    t = ":".join(norm(t).split(":")[:4])
    return CNIDARIA_FIX[1] if t == CNIDARIA_FIX[0] else t


def top(d):
    d = json.loads(d.replace("'", '"')) if isinstance(d, str) else d
    return next(iter(d.items())) if isinstance(d, dict) and d else (None, np.nan)


# ---------- inputs
run = pd.read_json(BUNDLE / "trapiche_reannotations_mgnify_all_samples_v1.1.3.ndjson.gz", lines=True)
g = run.final_selected_prediction_GOLD.map(top)
a = run.final_selected_prediction.map(top)
run["pred_gold"], run["score"] = g.str[0].map(lambda x: gold4(x) if x else None), g.str[1].astype(float)
run["pred_amnd"] = a.str[0].map(lambda x: norm(x) if x else None)
assert (a.str[1].astype(float).fillna(-9) == run.score.fillna(-9)).all()  # one score per call

cur = pd.read_csv(BUNDLE / "manual_curation_confident_281_samples.tsv", sep="\t")
cur = cur[cur.used_for_f1 == "yes"].copy()
cur["truth"] = cur.curated_biome_trimmed_4_levels.str.replace(*CNIDARIA_FIX, regex=False)
hits = run[run.sample_id.isin(cur.sample_accession)].copy()
hits["same_study"] = hits.project_primary_accession == hits.sample_id.map(dict(zip(cur.sample_accession, cur.study_accession)))
hits = hits.sort_values("same_study", ascending=False).drop_duplicates("sample_id").set_index("sample_id")
for c in ("pred_gold", "pred_amnd", "score"):
    cur[c] = cur.sample_accession.map(hits[c])
cur["study"] = cur.study_accession.fillna("no_study_" + cur.sample_accession)
assert len(cur) == 267 and cur.pred_amnd.notna().all()
repo_cur = pd.read_csv(SUP / "CONFIDENT_CURATION_TSV_v1.1.3_cnidaria_fix.tsv", sep="\t").set_index("ext_sample_id")
assert (cur.set_index("sample_accession").pred_gold == repo_cur.loc[cur.sample_accession].trapiche_normalized_prediction.values).all()
print("same curated predictions as script 16 / Figure 3")

h = json.loads(Path("DATA/trapiche_ontology_hierarchy.json").read_text())
gold2amnd = {norm(k): norm(v) for k, v in h["gold"].items()}  # 02.2 cell 14


def to_amnd(t):
    """GOLD -> amended. The map covers the terms Trapiche models; for a deeper or unmodelled curated
    label, map its deepest mapped ancestor and keep the remaining levels as they are (the pair
    collapse works on tokens, so these still reach a pair when one exists)."""
    parts = t.rstrip(")").split(":")
    for i in range(len(parts), 0, -1):
        k = ":".join(parts[:i])
        if k in gold2amnd:
            return ":".join([gold2amnd[k]] + parts[i:])
    raise KeyError(t)


cur["truth_amnd"] = cur.truth.map(to_amnd)
n_direct = int(cur.truth.isin(gold2amnd.keys()).sum())
print(f"curated labels mapped directly: {n_direct}, through an ancestor: {len(cur) - n_direct}")

# ---------- Figure 2 pair collapse
amend_id_map = json.loads(C.AMND_ID_MAP.read_text())
keep_terms = C.build_keep_terms(amend_id_map)
pair = lambda t: C.get_matching_minimal_info_terms(t, keep_terms).capitalize()  # noqa: E731
cur["y_true"] = cur.truth_amnd.map(pair)
cur["y_pred"] = cur.pred_amnd.map(pair)
n_partial = int((cur.y_true == "Partial").sum())
ev = cur[cur.y_true != "Partial"].reset_index(drop=True)
print(f"pair metric: {len(ev)} of {len(cur)} curated samples kept ({n_partial} with a ground truth that is not a full pair), "
      f"{ev.study.nunique()} clusters, {ev.y_true.nunique()} pairs")

# check the collapse on the Figure 2 benchmark itself: macro P/R/F1 of trapiche_full
bdf, _, _ = C.load_pair_data()
bp, br, bf = C.pair_macro(bdf.y_true.values, bdf.trapiche_full.values)
print(f"Figure 2b check, Trapiche (taxonomy + text): P {bp:.2f} R {br:.2f} F1 {bf:.2f}  (manuscript: 0.87, 0.75, 0.80)")
assert (round(bp, 2), round(br, 2), round(bf, 2)) == (0.87, 0.75, 0.80)

# ---------- threshold sweep with study bootstrap
yt = ev.y_true.values
sc = ev.score.fillna(-np.inf).values
studies = ev.study.astype("category")
codes, S = studies.cat.codes.values, len(studies.cat.categories)
rng = np.random.default_rng(SEED)
W = rng.multinomial(S, np.full(S, 1 / S), size=N_BOOT)[:, codes]  # per-sample multiplicities
rows = []
for t in TAUS:
    yp = np.where(sc >= t, ev.y_pred.values, NO_CALL)
    p, r, f = C.pair_macro(yt, yp)
    boot = np.array([C.pair_macro(yt, yp, weights=w.astype(float)) for w in W])
    lo, hi = np.nanpercentile(boot, 2.5, axis=0), np.nanpercentile(boot, 97.5, axis=0)
    rows.append({"tau": t, "n_kept": int((sc >= t).sum()), "coverage": (sc >= t).mean(),
                 "precision": p, "recall": r, "f1": f,
                 "precision_lo": lo[0], "precision_hi": hi[0], "recall_lo": lo[1], "recall_hi": hi[1],
                 "f1_lo": lo[2], "f1_hi": hi[2]})
curve = pd.DataFrame(rows)
curve = curve[curve.n_kept > 0]
curve.assign(n_reference=len(ev)).to_csv(SUP / f"Figure_3a_pair_metric{SUFFIX}.tsv", sep="\t", index=False)
allc, conf = curve.iloc[0], curve.loc[(curve.tau - TAU).abs().idxmin()]
best = curve.loc[curve.f1.idxmax()]
for name, r in [("all calls", allc), (f"score >= {TAU:g}", conf), (f"max F1 (tau {best.tau:.2g})", best)]:
    print(f"{name}: kept {r.n_kept}/{len(ev)} ({r.coverage * 100:.1f}%)  P {r.precision:.2f} ({r.precision_lo:.2f}-{r.precision_hi:.2f})"
          f"  R {r.recall:.2f} ({r.recall_lo:.2f}-{r.recall_hi:.2f})  F1 {r.f1:.2f} ({r.f1_lo:.2f}-{r.f1_hi:.2f})")
# paired difference in F1, tau vs all calls, same replicates
d = []
for w in W:
    f_all = C.pair_macro(yt, ev.y_pred.values, weights=w.astype(float))[2]
    f_tau = C.pair_macro(yt, np.where(sc >= TAU, ev.y_pred.values, NO_CALL), weights=w.astype(float))[2]
    d.append(f_tau - f_all)
d = np.array(d)
print(f"F1 difference (score >= {TAU:g} minus all calls): {conf.f1 - allc.f1:+.2f} "
      f"({np.nanpercentile(d, 2.5):+.2f} to {np.nanpercentile(d, 97.5):+.2f}), p = {2 * min((d <= 0).mean(), (d >= 0).mean()):.3f}")

# ---------- figure (Figure 2b right-panel style)
fig, ax = plt.subplots(figsize=(9.5, 8.5))
X, Y = np.meshgrid(np.linspace(0.001, 1, 500), np.linspace(0.001, 1, 500))
CS = ax.contour(X, Y, 2 * X * Y / (X + Y), np.arange(0.1, 1.0, 0.1), colors="gray", linewidths=1, alpha=0.7)
ax.clabel(CS, fmt="%.1f", fontsize=14, colors="gray", inline=True)
ax.plot(curve.recall, curve.precision, color="0.2", lw=3, zorder=3, label="score threshold")
for r, face, txt, off, ha in [(allc, "white", "all calls", (60, -75), "left"), (conf, BLUE, f"score ≥ {TAU:g}", (25, 45), "left")]:
    ax.errorbar(r.recall, r.precision, xerr=[[r.recall - r.recall_lo], [r.recall_hi - r.recall]],
                yerr=[[r.precision - r.precision_lo], [r.precision_hi - r.precision]],
                fmt="o", ms=13, mfc=face, mec=BLUE if face == BLUE else "0.2", mew=3, ecolor="0.2", elinewidth=1.5,
                capsize=4, zorder=5)
    ax.annotate(f"{txt}\nF1 {r.f1:.2f}", (r.recall, r.precision), xytext=off, textcoords="offset points",
                ha=ha, fontsize=16, color=BLUE if face == BLUE else "0.2")
ax.set_xlim(0, 1), ax.set_ylim(0, 1)
ax.set_xlabel("Recall (macro, biome pair)")
ax.set_ylabel("Precision (macro, biome pair)")
ax.set_title("Curated samples", fontsize=20, loc="left")
ax.text(0.02, 0.03, f"{len(ev)} samples, {ev.y_true.nunique()} biome pairs", transform=ax.transAxes,
        fontsize=15, color="0.35")
for ext in ("pdf", "png"):
    fig.savefig(IMG / f"Figure_3a_pair_metric{SUFFIX}.{ext}", dpi=300, bbox_inches="tight",
                metadata={"CreationDate": None} if ext == "pdf" else None)
print("written", IMG / f"Figure_3a_pair_metric{SUFFIX}.pdf")

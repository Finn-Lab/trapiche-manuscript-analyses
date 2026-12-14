#!/usr/bin/env python
"""Is the 0.01 confidence threshold specific to the curated set? (Supplementary Figure 7)

The threshold (score >= 0.01) was chosen on the curated MGnify samples (Figure 3a). Here the same
F1-versus-coverage curve is computed on the independent benchmark (Figure 2's 4,459-sample pair set,
Trapiche v1.1.5 taxonomy + text predictions and scores) and shown with the curated (Figure 3a) and
MGnify-label (Supplementary Figure 5) curves, read from their tables.
Metric, thresholds and study bootstrap are those of TOOLS/AD_HOC/16_figure3_confident_calls.py
(per-sample partial-credit pair F1, fig3_pairs.py; 1,000 multinomial study draws, seed 20261209).
Run from the repo root with PYTHONHASHSEED=0 (the pair collapse needs it):
    python benchmark/supp_analyses_2026-12-10/scripts/02_threshold_stability.py
Outputs in benchmark/supp_analyses_2026-12-10/threshold/.
"""
import os
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D

sys.path.insert(0, "TOOLS/AD_HOC")
sys.path.insert(0, "benchmark/expert_bootstrap_2026-12-08/scripts")
import common as C  # noqa: E402
C.ensure_hash_seed()
import fig3_pairs as FP  # noqa: E402

OUT = Path("benchmark/supp_analyses_2026-12-10/threshold")
SUP = Path("MATERIAL/SUPPLEMENTARY_MATERIAL")
A = Path("benchmark/v1.1.5_rerun_2026-12-10/analysis")
TAU, N_BOOT, SEED = 0.01, 1000, 20261209
TAUS = np.r_[-np.inf, 10 ** np.linspace(-12, 0, 121)]  # as script 16
REPORT_TAUS = [0.001, 0.005, 0.01, 0.02, 0.05, 0.1]


def f1(p, r):
    p, r = np.asarray(p, float), np.asarray(r, float)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(p + r > 0, 2 * p * r / (p + r), 0.0)


def f1_curve(df):
    """Verbatim logic of script 16's f1_curve."""
    pr = np.array([FP.pair_pr(t, p) for t, p in zip(df.truth_pair, df.pred_pair)])
    sc = df.score.fillna(-np.inf).values
    cat = df.study.astype("category"); codes = cat.cat.codes.values; S = len(cat.cat.categories)
    w = np.random.default_rng(SEED).multinomial(S, np.full(S, 1 / S), size=N_BOOT)
    kept, sp, sr = (np.zeros((S, len(TAUS))) for _ in range(3))
    for j, t in enumerate(TAUS):
        m = sc >= t
        kept[:, j] = np.bincount(codes[m], minlength=S)
        sp[:, j] = np.bincount(codes[m], weights=pr[m, 0], minlength=S)
        sr[:, j] = np.bincount(codes[m], weights=pr[m, 1], minlength=S)
    nk = w @ kept
    with np.errstate(invalid="ignore", divide="ignore"):
        pb, rb = (w @ sp) / nk, (w @ sr) / nk
    fb = f1(pb, rb)
    n = kept.sum(0)
    P, R = sp.sum(0) / np.where(n > 0, n, np.nan), sr.sum(0) / np.where(n > 0, n, np.nan)
    q = lambda x, v: np.nanpercentile(x, v, axis=0)  # noqa: E731
    out = pd.DataFrame({"n_reference": len(df), "tau": TAUS, "n_kept": n.astype(int), "coverage": n / len(df),
                        "precision": P, "recall": R, "f1": f1(P, R),
                        "precision_lo": q(pb, 2.5), "precision_hi": q(pb, 97.5), "recall_lo": q(rb, 2.5),
                        "recall_hi": q(rb, 97.5), "f1_lo": q(fb, 2.5), "f1_hi": q(fb, 97.5)})
    keep = out.n_kept.values > 0
    return out[keep], fb[:, keep]


# ---- benchmark curve
t = pd.read_csv(A / "intermediate/pair_eval_table.tsv", sep="\t")
d = json.loads((A / "inputs/compiled_predictions_v1.1.5.json").read_text())
gt, pg = d["ground_truth"]["AMND"], d["predictions"]["AMND"]["trapiche_full"]
bench = pd.DataFrame({"sample": t["sample"], "study": t["study"].astype(str),
                      "truth_pair": [FP.pair_of(gt[s][0], True) for s in t["sample"]],
                      "pred_pair": [FP.pair_of(pg[s][0]) for s in t["sample"]],
                      "score": [pg[s][1] for s in t["sample"]]})
assert bench.truth_pair.notna().all()
curve_b, fb_b = f1_curve(bench)
curve_b.to_csv(OUT / "benchmark_partial_f1_curve_v1.1.5.tsv", sep="\t", index=False)
ref = pd.read_csv(SUP / "Benchmark_partial_f1_v1.1.3.tsv", sep="\t").set_index("method").loc["Trapiche (taxonomy + text)", "f1"]
assert abs(curve_b.f1.iloc[0] - ref) < 1e-9, (curve_b.f1.iloc[0], ref)  # all calls = the 0.85 quoted in the Discussion

curves = {"Curated MGnify samples": pd.read_csv(SUP / "Figure_3a_partial_f1_v1.1.3_conf0.01.tsv", sep="\t"),
          "MGnify annotations": pd.read_csv(SUP / "Supp_Fig5_partial_f1_mgnify_v1.1.3_conf0.01.tsv", sep="\t"),
          "Benchmark": curve_b}

# ---- summary: F1 and coverage at all calls and at fixed thresholds; the threshold with the highest F1
rows = []
for name, c in curves.items():
    c = c.reset_index(drop=True)
    rows.append(dict(reference=name, threshold="all calls", **c.iloc[0][["n_reference", "n_kept", "coverage", "f1", "f1_lo", "f1_hi"]].to_dict()))
    for tau in REPORT_TAUS:
        r = c.loc[(c.tau - tau).abs().idxmin()]
        rows.append(dict(reference=name, threshold=f"{tau:g}", **r[["n_reference", "n_kept", "coverage", "f1", "f1_lo", "f1_hi"]].to_dict()))
    ok = c[c.coverage >= 0.5]
    best = ok.loc[ok.f1.idxmax()]
    rows.append(dict(reference=name, threshold=f"max F1 with >=50% kept (tau {best.tau:.2g})",
                     **best[["n_reference", "n_kept", "coverage", "f1", "f1_lo", "f1_hi"]].to_dict()))
summ = pd.DataFrame(rows)
summ.to_csv(OUT / "threshold_stability_summary.tsv", sep="\t", index=False, float_format="%.4f")
j = int(np.argmin(np.abs(curve_b.tau.values - TAU)))
dd = fb_b[:, j] - fb_b[:, 0]
diff = dict(reference="Benchmark", f1_all=curve_b.f1.iloc[0], f1_at_0_01=curve_b.f1.iloc[j],
            diff=curve_b.f1.iloc[j] - curve_b.f1.iloc[0], diff_lo=np.nanpercentile(dd, 2.5),
            diff_hi=np.nanpercentile(dd, 97.5), p_boot=2 * min((dd <= 0).mean(), (dd >= 0).mean()),
            coverage_at_0_01=curve_b.coverage.iloc[j])
pd.DataFrame([diff]).to_csv(OUT / "benchmark_threshold_difference.tsv", sep="\t", index=False, float_format="%.4f")
print(summ.round(3).to_string(index=False)); print(diff)

# ---- Supplementary Figure 7 (same style as Figure 3a)
for _f in sorted(Path(os.environ.get("FONT_DIR", "fonts")).glob("**/LiberationSans-*.ttf")):
    font_manager.fontManager.addfont(str(_f))
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
                     "lines.linewidth": 3, "axes.linewidth": 1.5, "pdf.fonttype": 42, "ps.fonttype": 42,
                     "axes.spines.top": False, "axes.spines.right": False})
COL = {"Curated MGnify samples": "#4a7fa8", "MGnify annotations": matplotlib.colormaps["Greys"](0.5),
       "Benchmark": matplotlib.colormaps["Greys"](0.85)}
fig = plt.figure(figsize=(7.2 + 9, 6.5 + 9)); W, H = fig.get_size_inches()
ax = fig.add_axes([4.5 / W, 4.5 / H, 7.2 / W, 6.5 / H]); ax.tick_params(labelsize=20)
for name, c in curves.items():
    c = c.reset_index(drop=True); a0 = c.iloc[0]; at = c.loc[(c.tau - TAU).abs().idxmin()]
    ax.fill_between(c.coverage * 100, c.f1_lo, c.f1_hi, color=COL[name], alpha=0.15, lw=0)
    ax.plot(c.coverage * 100, c.f1, color=COL[name])
    ax.plot(a0.coverage * 100, a0.f1, "o", ms=11, mfc="white", mec=COL[name], mew=2.5, zorder=5)
    ax.plot(at.coverage * 100, at.f1, "o", ms=12, color=COL[name], mec="white", mew=2, zorder=6)
ax.set_xlim(0, 102); ax.set_ylim(0, 1.03)
ax.set_yticks(np.arange(0, 1.01, 0.2), [f"{v:g}" for v in np.arange(0, 1.01, 0.2).round(1)])
ax.set_xlabel("Samples keeping a call (%)", fontsize=22); ax.set_ylabel("F1 score", fontsize=22)
ax.grid(axis="y", ls="--", alpha=0.5)
h = [Line2D([], [], color=COL[n], label=n) for n in curves] + [
    Line2D([], [], ls="", marker="o", ms=11, color="0.3", mec="white", label=f"score ≥ {TAU:g}"),
    Line2D([], [], ls="", marker="o", ms=10, mfc="white", mec="0.3", mew=2.5, label="all calls")]
ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False, fontsize=16)
for ext in ("pdf", "png"):
    fig.savefig(OUT / f"Supp_Fig7_threshold_stability.{ext}", dpi=300, bbox_inches="tight",
                metadata={"CreationDate": None} if ext == "pdf" else None)
print("written", OUT / "Supp_Fig7_threshold_stability.pdf")

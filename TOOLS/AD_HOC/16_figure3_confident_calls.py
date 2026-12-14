#!/usr/bin/env python
"""Figure 3 and Supplementary Figures 3, 5 and 6: confident calls (Trapiche v1.1.3).

Background: an earlier Figure 3a (sunburst) sized its wedges by 21,990 shallow-study predictions and coloured them by
per-term F1 on 267 curated samples. 1,246 of those predictions (5.7%) are
root:Host-associated:Microbial:Bacteria. The text constraint makes these calls, and their score is
near zero (taxonomy_prediction.from_probs_to_pred keeps only text-allowed labels, whatever the
taxonomy model gives them). In the curated set this class is predicted 22 times and is right 0
times. The score flags these calls, and other poor ones, so the figure now separates confident
calls (score >= TAU) from the rest.

Main-text panels (biome pairs of Figure 2a, see fig3_pairs.py; needs PYTHONHASHSEED=0, set on start):
  a  F1 score on the curated set as the score threshold rises, against the share of samples keeping a
     call, with a 95% study-bootstrap band; TAU marked. Each sample is scored on the terms of its
     Ecosystem Category:Type pair: precision = matched / predicted terms, recall = matched / reference
     terms, the Type matching only when the Category does. Curated samples whose label does not reach a
     pair are left out, as in Figure 2. Precision and recall are averaged over the samples that keep a
     call, and F1 is their harmonic mean.
  b  shallow-study samples per pair (>= 100 samples; human respiratory system, with no curated sample, and
     non_defined digestive system merged into non_human, see fig3_pairs.MERGE), confident calls only, plus
     other biomes and a "no confident call" bar; beside each row, an F1 score on the curated samples
     (precision over the calls predicted in the row, recall over the calls labelled in it), with a 95%
     sample-bootstrap interval.
Supplementary:
  Supp_Fig5_partial_f1_mgnify: panel a with MGnify sample biomes that reach a pair as reference,
    restricted to samples outside the taxonomy model's training set.
  Supp_Fig3_deep_biome_gain: % increase in deep-biome sample counts, counting only confident shallow calls;
     terms with F1 >= 0.7 and at least MIN_SUPPORT curated samples (per-term F1 on the curated set,
     with low-score calls counted as no call).
  Supp_Fig3_example_projects: the three example projects as bars, with low-score calls in their own bar.

Same normalisation and per-term metric as 02.3_FIGURE_3_v1.1.3.ipynb (cells 4, 11, 19-20), with
invertebrates:cnidaria counted as cnidaria on both sides (TOOLS/AD_HOC/15_figure3a_cnidaria_fix.py).
Before anything is drawn, the script checks that it reproduces with no threshold:
  - the Figure 3a counts and F1 in figure3a_sunburst_term_f1.tsv (first deposit version only),
  - the curated predictions in MATERIAL/SUPPLEMENTARY_MATERIAL/CONFIDENT_CURATION_TSV_v1.1.3_cnidaria_fix.tsv,
  - MATERIAL/SUPPLEMENTARY_MATERIAL/Figure_3b_percentage_increase_v1.1.3.tsv,
and stops if any differ.

Inputs come from the Zenodo bundle only, so readers can rerun it:
    python TOOLS/AD_HOC/16_figure3_confident_calls.py <bundle dir>
Run from the repo root. Needs pandas, numpy, matplotlib and scikit-learn (benchmark/expert_bootstrap_2026-12-08/environment_bootstrap_venv.txt).
Writes (suffix _v1.1.3_conf0.01; existing files are not touched):
    MATERIAL/IMAGES/Figure_3{a,b}_*{SUFFIX}.{pdf,png}, Supp_Fig3_*{SUFFIX}.{pdf,png}
    MATERIAL/SUPPLEMENTARY_MATERIAL/Figure_3{a,b}_*{SUFFIX}.tsv, Supp_Fig3_*{SUFFIX}.tsv, Figure_3_summary{SUFFIX}.tsv
"""
import sys
import warnings
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
import pandas as pd

sys.path.insert(0, "TOOLS/AD_HOC")
sys.path.insert(0, "benchmark/expert_bootstrap_2026-12-08/scripts")
import common as C  # noqa: E402  (Figure 2 code)
C.ensure_hash_seed()  # the Figure 2 pair collapse needs PYTHONHASHSEED=0 (see fig3_pairs.py)
import fig3_pairs as FP  # noqa: E402

warnings.filterwarnings("ignore", "All-NaN slice", RuntimeWarning)  # thresholds where a bootstrap draw keeps nothing
BUNDLE = Path(sys.argv[1])
SUP = Path("MATERIAL/SUPPLEMENTARY_MATERIAL")
IMG = Path("MATERIAL/IMAGES")
TAU = 0.01           # a call is confident when its final score >= TAU (chosen 2026-12-09)
MIN_SUPPORT = 5      # panel c: curated samples (TP + FN) a term needs
N_BOOT, SEED = 1000, 20261209
SUFFIX = "_v1.1.3_conf0.01"
CNIDARIA_FIX = ("root:host_associated:invertebrates:cnidaria", "root:host_associated:cnidaria")
BAC = "root:host_associated:microbial:bacteria"
NO_CALL = "root:no_confident_call"
FIG3C_PROJECTS = ["PRJNA355323", "PRJEB6345", "PRJEB15194"]  # the three studies discussed in the manuscript (old Figure 3b)

# style of the Figure 2 manuscript panels (benchmark/expert_bootstrap_2026-12-08/scripts/04_figures.py), in Arial.
# Where Arial is not installed, Liberation Sans (SIL OFL, same glyph widths as Arial) is used if its TTF files
# are in the folder given by the environment variable FONT_DIR.
import os  # noqa: E402
from matplotlib import font_manager  # noqa: E402
for _f in sorted(Path(os.environ.get("FONT_DIR", "fonts")).glob("**/LiberationSans-*.ttf")):
    font_manager.fontManager.addfont(str(_f))
plt.rcParams.update({
    "font.size": 20, "font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"], "axes.labelsize": 22, "axes.titlesize": 24,
    "xtick.labelsize": 18, "ytick.labelsize": 18, "legend.fontsize": 16, "lines.linewidth": 3,
    "axes.linewidth": 1.5, "pdf.fonttype": 42, "ps.fonttype": 42,
    "axes.spines.top": False, "axes.spines.right": False,
})
GREYS = [matplotlib.colormaps["Greys"](v) for v in (0.85, 0.6, 0.35, 0.18)]
# Figures 3a and 3b share one plot-area height and one set of font sizes, so scaled to the same plot height
# their text is the same size.
PLOT_H = 6.5  # inches
FS_TICK, FS_LABEL, FS_SMALL = 20, 22, 18  # tick labels; axis labels; value labels and keys


def fixed_axes(widths, gap=0.35, sharey=False):
    """Figure whose axes have exact sizes in inches (PLOT_H tall); the margins are cropped when saving."""
    margin = 4.5
    fig = plt.figure(figsize=(sum(widths) + gap * (len(widths) - 1) + 2 * margin, PLOT_H + 2 * margin))
    W, H = fig.get_size_inches()
    axes, x = [], margin
    for w in widths:
        ax = fig.add_axes([x / W, margin / H, w / W, PLOT_H / H], sharey=axes[0] if sharey and axes else None)
        ax.tick_params(labelsize=FS_TICK)
        axes.append(ax)
        x += w + gap
    return fig, axes
BLUE = "#4a7fa8"


# ---------- helpers (notebook cells 4 and 11)
def normalise_trapiche_term(term):
    return term.lower().replace(" ", "_").replace("-", "_") if term else None


def gold4(term):
    """GOLD term trimmed to 4 levels, normalised, cnidaria fix (notebook gold4, amend=False)."""
    if not isinstance(term, str) or not term:
        return None
    return normalise_trapiche_term(":".join(term.lower().split(":")[:4])).replace(*CNIDARIA_FIX)


def per_term_f1(truths, preds):
    """Notebook cell 11, unchanged (substring test kept as in the notebook)."""
    precision_dict, recall_dict = {}, {}
    for true, pred in zip(truths, preds):
        _true, _pred = true.split(":"), pred.split(":")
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


def under(pred, term):
    """pred is term or one of its descendants."""
    return pred == term or pred.startswith(term + ":")


def exact(truth, pred):
    """Exact match: the prediction is the reference label or refines it."""
    return under(pred, truth)


def level(term, k):
    return ":".join(term.split(":")[:k])


def label(term):
    parts = [p.replace("_", " ") for p in term.split(":")[1:]]
    parts = ["Host-associated" if p == "host associated" else p for p in parts]
    return " : ".join(p[:1].upper() + p[1:] for p in parts) if parts else "Root"


def save(fig, stem):
    for ext in ("pdf", "png"):
        fig.savefig(IMG / f"{stem}{SUFFIX}.{ext}", dpi=300, bbox_inches="tight",
                    metadata={"CreationDate": None} if ext == "pdf" else None)  # no timestamp: reruns give identical files
    plt.close(fig)
    print("written", IMG / f"{stem}{SUFFIX}.pdf")


# ---------- inputs
run = pd.read_json(BUNDLE / "trapiche_reannotations_mgnify_all_samples_v1.1.3.ndjson.gz", lines=True)
top = run.final_selected_prediction_GOLD.map(lambda d: next(iter(d.items())) if isinstance(d, dict) and d else (None, np.nan))
run["pred"] = top.str[0].map(gold4)
run["score"] = top.str[1].astype(float)
run["pred_amnd"] = run.final_selected_prediction.map(lambda d: next(iter(d)) if isinstance(d, dict) and d else None)

shallow = pd.read_csv(BUNDLE / "trapiche_reannotations_shallow_studies_v1.1.3.tsv", sep="\t")
shallow["pred"] = shallow.final_selected_prediction_GOLD.map(gold4)
shallow["confident"] = shallow.score >= TAU
shallow["pred_pair"] = shallow.final_selected_prediction.map(FP.pair_of)
assert len(shallow) == 21990

cur = pd.read_csv(BUNDLE / "manual_curation_confident_281_samples.tsv", sep="\t")
cur = cur[cur.used_for_f1 == "yes"].copy()
cur["truth"] = cur.curated_biome_trimmed_4_levels.str.replace(*CNIDARIA_FIX, regex=False)
# curated sample -> its v1.1.3 record, preferring the study it was curated in (notebook cell 9)
hits = run[run.sample_id.isin(cur.sample_accession)].copy()
hits["same_study"] = hits.project_primary_accession == hits.sample_id.map(dict(zip(cur.sample_accession, cur.study_accession)))
hits = hits.sort_values("same_study", ascending=False).drop_duplicates("sample_id").set_index("sample_id")
cur["pred"] = cur.sample_accession.map(hits.pred)
cur["score"] = cur.sample_accession.map(hits.score)
cur["pred_amnd"] = cur.sample_accession.map(hits.pred_amnd)
cur["study"] = cur.study_accession.fillna("no_study_" + cur.sample_accession)  # own bootstrap cluster
assert cur.pred.notna().all() and len(cur) == 267
# Figure 2a biome pairs (fig3_pairs.py): the reference pair of each curated label, and the predicted pair.
# Panels a and b use the curated samples whose label reaches a full pair, as Figure 2 does.
cur["truth_pair"] = cur.truth.map(FP.gold_to_amended).map(lambda t: FP.pair_of(t, True))
cur["pred_pair"] = cur.pred_amnd.map(FP.pair_of)
curp = cur[cur.truth_pair.notna()].reset_index(drop=True)

# ---------- reproduction checks (no threshold)
repo_cur = pd.read_csv(SUP / "CONFIDENT_CURATION_TSV_v1.1.3_cnidaria_fix.tsv", sep="\t").set_index("ext_sample_id")
assert (cur.set_index("sample_accession").pred == repo_cur.loc[cur.sample_accession].trapiche_normalized_prediction.values).all()
assert (cur.set_index("sample_accession").truth == repo_cur.loc[cur.sample_accession].confident_curation_cnidaria_fix.values).all()
f1_all = per_term_f1(cur.truth, cur.pred)
# figure3a_sunburst_term_f1.tsv is in the first version of the data deposit only; skip the check without it
if (BUNDLE / "figure3a_sunburst_term_f1.tsv").exists():
    ref3a = pd.read_csv(BUNDLE / "figure3a_sunburst_term_f1.tsv", sep="\t").set_index("term")
    n_node = Counter(level(t, i) for t in shallow.pred for i in range(1, len(t.split(":")) + 1))
    assert all(n_node[t] == ref3a.loc[t, "n_samples"] for t in ref3a.index)
    for t in ref3a.index[ref3a.f1.notna()]:
        assert abs(f1_all.get(t, {"f1score": 0})["f1score"] - ref3a.loc[t, "f1"]) < 1e-3, t
    print("no threshold: reproduces figure3a_sunburst_term_f1.tsv")
print("no threshold: reproduces the v1.1.3 curated predictions")

studies = pd.read_csv(BUNDLE / "mgnify_studies.tsv", sep="\t", usecols=["MGYS_ACCESSION", "BIOME_LINEAGE"])
links = pd.read_csv(BUNDLE / "mgnify_study_sample_links.tsv", sep="\t")
deep = links.merge(studies, left_on="mgnify_study_accession", right_on="MGYS_ACCESSION")
deep = deep[deep.BIOME_LINEAGE.str.split(":").str.len() > 2]
assert len(deep) == 432861, len(deep)
n_deep_by_term = deep.BIOME_LINEAGE.map(lambda x: normalise_trapiche_term(":".join(x.lower().split(":")[:4]))).value_counts()


def gain_table(shallow_preds, f1score):
    """Notebook cell 20, plus curated support."""
    n_shallow = Counter(shallow_preds)
    rows = []
    for term in set(n_deep_by_term.index) | set(n_shallow):
        s = f1score.get(term)
        if s is None or s["f1score"] < 0.7:
            continue
        n_prev, n_sh = int(n_deep_by_term.get(term, 0)), n_shallow.get(term, 0)
        rows.append({"term": ":".join(term.split(":")[2:]).capitalize(), "gold_term": term, "n_previous": n_prev,
                     "n_updated": n_prev + n_sh, "pct_change": float("inf") if n_prev == 0 else 100 * n_sh / n_prev,
                     "f1": s["f1score"], "curated_support": s["tp"] + s["fn"], "precision": s["precision"], "recall": s["recall"]})
    return pd.DataFrame(rows).sort_values(["pct_change", "term"], ascending=[False, True])  # term breaks ties: stable order


ref3b = pd.read_csv(SUP / "Figure_3b_percentage_increase_v1.1.3.tsv", sep="\t").set_index("term")
chk = gain_table(shallow.pred, f1_all).set_index("term")
assert set(chk.index) == set(ref3b.index), set(chk.index) ^ set(ref3b.index)
assert (chk.loc[ref3b.index, ["n_previous", "n_updated"]].values == ref3b[["n_previous", "n_updated"]].values).all()
print("no threshold: reproduces Figure_3b_percentage_increase_v1.1.3.tsv")

summary = []


def note(what, value):
    summary.append({"quantity": what, "value": value})
    print(f"  {what}: {value}")


# ---------- panel a: F1 vs coverage, partial credit at Ecosystem Category and Ecosystem Type
TAUS = np.r_[-np.inf, 10 ** np.linspace(-12, 0, 121)]  # -inf: every call, including scores of -1


partial_pr = FP.pair_pr  # per-sample precision and recall over the terms of the Figure 2a pair


def f1(p, r):
    p, r = np.asarray(p, float), np.asarray(r, float)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(p + r > 0, 2 * p * r / (p + r), 0.0)


def boot_weights(study):
    """Study-level bootstrap: multinomial study multiplicities (N_BOOT x studies) and each sample's study code."""
    cat = study.astype("category")
    S = len(cat.cat.categories)
    rng = np.random.default_rng(SEED)
    return rng.multinomial(S, np.full(S, 1 / S), size=N_BOOT), cat.cat.codes.values, S


def f1_curve(df):
    """Per threshold: share of samples keeping a call, and precision, recall and F1 averaged over them,
    with 95% study-bootstrap intervals. df needs truth_pair (a full pair), pred_pair, score, study."""
    pr = np.array([partial_pr(t, p) for t, p in zip(df.truth_pair, df.pred_pair)])
    sc = df.score.fillna(-np.inf).values
    w, codes, S = boot_weights(df.study)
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
    return out[out.n_kept > 0], fb


def at_tau(curve):
    return curve.iloc[0], curve.loc[(curve.tau - TAU).abs().idxmin()]


def draw_f1(curve, stem):
    """One F1 line with its bootstrap band; all calls and TAU marked; key below the axes, no other text."""
    from matplotlib.lines import Line2D
    a0, at = at_tau(curve)
    fig, (ax,) = fixed_axes([7.2])
    ax.fill_between(curve.coverage * 100, curve.f1_lo, curve.f1_hi, color=GREYS[0], alpha=0.18, lw=0)
    ax.plot(curve.coverage * 100, curve.f1, color=GREYS[0])
    ax.plot(a0.coverage * 100, a0.f1, "o", ms=12, mfc="white", mec=GREYS[0], mew=2.5, zorder=5)
    ax.plot(at.coverage * 100, at.f1, "o", ms=13, color=BLUE, mec="white", mew=2, zorder=6)
    ax.annotate(f"{a0.f1:.2f}", (a0.coverage * 100, a0.f1), xytext=(-12, -12), textcoords="offset points",
                ha="right", va="top", fontsize=FS_SMALL, color="0.2")
    ax.annotate(f"{at.f1:.2f}", (at.coverage * 100, at.f1), xytext=(12, 10), textcoords="offset points",
                ha="left", va="bottom", fontsize=FS_SMALL, color=BLUE)
    ax.set_xlim(0, 102)
    ax.set_ylim(0, 1.03)
    ax.set_yticks(np.arange(0, 1.01, 0.2), [f"{v:g}" for v in np.arange(0, 1.01, 0.2).round(1)])
    ax.set_xlabel("Samples keeping a call (%)", fontsize=FS_LABEL)
    ax.set_ylabel("F1 score", fontsize=FS_LABEL)
    ax.grid(axis="y", ls="--", alpha=0.5)  # reference lines at every 0.2
    ax.legend(handles=[Line2D([], [], color=GREYS[0], label="F1 score"),
                       Line2D([], [], ls="", marker="o", ms=12, color=BLUE, mec="white", label=f"score ≥ {TAU:g}"),
                       Line2D([], [], ls="", marker="o", ms=11, mfc="white", mec=GREYS[0], mew=2.5, label="all calls")],
              loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False, fontsize=FS_SMALL,
              handletextpad=0.4, columnspacing=1.2)
    save(fig, stem)


def report(curve, fb, name):
    for nm, r in zip(("all calls", f"score >= {TAU:g}"), at_tau(curve)):
        note(f"{name}, {nm}: samples kept", f"{int(r.n_kept):,} / {int(r.n_reference):,} ({r.coverage * 100:.1f}%)")
        note(f"{name}, {nm}: precision / recall / F1 (95% study bootstrap)",
             f"{r.precision:.2f} ({r.precision_lo:.2f}-{r.precision_hi:.2f}) / {r.recall:.2f} ({r.recall_lo:.2f}-{r.recall_hi:.2f})"
             f" / {r.f1:.2f} ({r.f1_lo:.2f}-{r.f1_hi:.2f})")
    j = int((curve.tau - TAU).abs().idxmin())
    d = fb[:, j] - fb[:, 0]
    a0, at = at_tau(curve)
    note(f"{name}, F1 difference, score >= {TAU:g} minus all calls",
         f"{at.f1 - a0.f1:+.2f} ({np.nanpercentile(d, 2.5):+.2f} to {np.nanpercentile(d, 97.5):+.2f}), "
         f"bootstrap p = {2 * min((d <= 0).mean(), (d >= 0).mean()):.3f}")


print("\npanel a (curated):")
note("curated samples whose label reaches a Figure 2a pair", f"{len(curp)} / {len(cur)}, {curp.study.nunique()} studies, "
     f"{curp.truth_pair.nunique()} pairs")
curve_cur, fb_cur = f1_curve(curp)
curve_cur.to_csv(SUP / f"Figure_3a_partial_f1{SUFFIX}.tsv", sep="\t", index=False)
draw_f1(curve_cur, "Figure_3a_partial_f1")
report(curve_cur, fb_cur, "curated")
low = curp[~(curp.score >= TAU)]
pr_low = np.array([partial_pr(t, p) for t, p in zip(low.truth_pair, low.pred_pair)])
c_low = f1_curve(low)[0].iloc[0]
note(f"curated, score < {TAU:g} (discarded): F1 (95% study bootstrap)",
     f"{c_low.f1:.2f} ({c_low.f1_lo:.2f}-{c_low.f1_hi:.2f}) on {len(low)} samples")
pr_all = np.array([partial_pr(t, q) for t, q in zip(curp.truth_pair, curp.pred_pair)])
note("curated, samples where precision != recall (prediction above pair level)", int((pr_all[:, 0] != pr_all[:, 1]).sum()))

print("supplementary: F1 curve against MGnify labels:")
mg = run[run.pred.notna()].copy()
mg["truth_full"] = mg.sample_biome.where(mg.sample_biome.notna(), mg.project_biome)
mg = mg[~mg.sample_id.isin(cur.sample_accession)].copy()
# Exclude samples in the taxonomy model's training set (training_set_taxonomy_classifier.tsv): 71% of the
# MGnify reference was used to train the taxonomy classifier, so only samples it has not seen are scored (2026-12-10).
_train = set(pd.read_csv(BUNDLE / "training_set_taxonomy_classifier.tsv", sep="\t", usecols=[0]).iloc[:, 0].astype(str))
note("MGnify labels: samples dropped as in the taxonomy training set",
     int((mg.sample_id.astype(str).isin(_train) | mg.sample_primary_accession.astype(str).isin(_train)).sum()))
mg = mg[~(mg.sample_id.astype(str).isin(_train) | mg.sample_primary_accession.astype(str).isin(_train))].copy()
mg["truth_pair"] = mg.truth_full.map(FP.gold_to_amended).map(lambda t: FP.pair_of(t, True))
mg = mg[mg.truth_pair.notna()].copy()
mg["pred_pair"], mg["study"] = mg.pred_amnd.map(FP.pair_of), mg.project_primary_accession.fillna(mg.project_id)
curve_mg, fb_mg = f1_curve(mg)
curve_mg.to_csv(SUP / f"Supp_Fig5_partial_f1_mgnify{SUFFIX}.tsv", sep="\t", index=False)
draw_f1(curve_mg, "Supp_Fig5_partial_f1_mgnify")
report(curve_mg, fb_mg, "MGnify labels")
note("MGnify labels: studies", mg.study.nunique())

# ---------- panel b: confident reannotation of shallow studies, with curated precision
print("\npanel b:")
conf = shallow[shallow.confident]
note("shallow samples with a confident call", f"{len(conf):,} / {len(shallow):,} ({len(conf) / len(shallow) * 100:.1f}%)")
note("shallow samples without (score < TAU)", f"{(~shallow.confident).sum():,}")
# F1 per row on the curated samples, defined as in panel a but restricted to the row: precision averaged over
# the curated confident calls predicted in the row, recall averaged over the curated confident calls whose
# curated label is in the row, F1 their harmonic mean; undefined (no point) when the row has no curated call
# predicted in it or none labelled in it, as Figure 2 (zero_division=nan). 95% interval:
# 1,000 bootstrap replicates of curated samples; with 1-15 curated studies per row a study bootstrap is
# unstable, so samples are treated as independent here; the caption says so.
codes_cur = curp.study.astype("category").cat.codes.values
pr_cur = np.array([partial_pr(t, q) for t, q in zip(curp.truth_pair, curp.pred_pair)])
conf_cur = (curp.score >= TAU).values
W_s = np.random.default_rng(SEED).multinomial(len(curp), np.full(len(curp), 1 / len(curp)), size=N_BOOT)


def row_f1(pm, tm):
    """F1 of one row: pm = curated calls predicted in it, tm = curated calls whose label is in it."""
    with np.errstate(invalid="ignore", divide="ignore"):
        pb = (W_s[:, pm] @ pr_cur[pm, 0]) / W_s[:, pm].sum(1)
        rb = (W_s[:, tm] @ pr_cur[tm, 1]) / W_s[:, tm].sum(1)
    fb = np.where(np.isnan(pb) | np.isnan(rb), np.nan, f1(pb, rb))
    P = pr_cur[pm, 0].mean() if pm.any() else np.nan
    R = pr_cur[tm, 1].mean() if tm.any() else np.nan
    u = pm | tm
    ok = pm.any() and tm.any()
    return {"curated_n": int(u.sum()), "curated_predicted": int(pm.sum()), "curated_labelled": int(tm.sum()),
            "curated_studies": int(len(set(codes_cur[u]))),
            "precision": P, "recall": R, "f1": float(f1(P, R)) if ok else np.nan,
            "f1_lo": np.nanpercentile(fb, 2.5) if ok else np.nan,
            "f1_hi": np.nanpercentile(fb, 97.5) if ok else np.nan}


# confident calls that stop above a pair (e.g. host_associated:algae) have no pair of their own: other biomes
by_pair = conf.pred_pair.where(conf.pred_pair.isin(set(FP.KEEP) | set(FP.MERGE.values())), "partial").value_counts()
DROP_ROWS = {"human:respiratory_system"}  # no curated sample: counted in other biomes (decided 2026-12-10)
rows = []
for term, n in by_pair.items():
    rows.append({"term": term, "label": FP.pair_label(term) if term != "partial" else "Above pair level",
                 "n_shallow_confident": int(n),
                 **row_f1(conf_cur & (curp.pred_pair == term).values, conf_cur & (curp.truth_pair == term).values),
                 "mean_score": float(conf[conf.pred_pair == term].score.mean()) if term != "partial" else np.nan})
tb = pd.DataFrame(rows).sort_values("n_shallow_confident", ascending=False)
MIN_BAR = 100
keep_bar = (tb.n_shallow_confident >= MIN_BAR) & (tb.term != "partial") & ~tb.term.isin(DROP_ROWS)
show, rest = tb[keep_bar], tb[~keep_bar]
n_low = int((~shallow.confident).sum())
# the two grouped bars get a point too: the other biomes pooled, and the calls below TAU (what the threshold removes)
other_rec = row_f1(conf_cur & ~curp.pred_pair.isin(show.term).values, conf_cur & ~curp.truth_pair.isin(show.term).values)
low_rec = row_f1(~conf_cur, ~conf_cur)
out_b = pd.concat([tb, pd.DataFrame([
    {"term": "other_biomes", "label": "Other biomes", "n_shallow_confident": int(rest.n_shallow_confident.sum()), **other_rec},
    {"term": NO_CALL, "label": "No confident call", "n_shallow_confident": 0, "n_shallow_low_score": n_low,
     **low_rec}])])
out_b.to_csv(SUP / f"Figure_3b_confident_reannotation{SUFFIX}.tsv", sep="\t", index=False)
note("panel b: other biomes (pairs with fewer than 100 confident samples, human respiratory system, calls above pair level)",
     f"{(rest.term != 'partial').sum()} pairs + {int(rest[rest.term == 'partial'].n_shallow_confident.sum())} calls above pair level, "
     f"{int(rest.n_shallow_confident.sum()):,} samples")
prec_rows = [r._asdict() for r in show.itertuples()] + [{"label": "Other biomes (pooled)", **other_rec},
                                                        {"label": f"No confident call (score < {TAU:g})", **low_rec}]
for r in prec_rows:
    note(f"panel b F1, {r['label']}", f"{r['f1']:.2f} ({r['f1_lo']:.2f}-{r['f1_hi']:.2f}); P {r['precision']:.2f} on "
         f"{r['curated_predicted']} predicted, R {r['recall']:.2f} on {r['curated_labelled']} labelled; "
         f"{r['curated_n']} curated samples from {r['curated_studies']} studies")

PT_SIZE = lambda n: 4 + 1.6 * np.sqrt(n)  # noqa: E731  marker size grows with curated support (area ~ n)
labels_b = list(show.label) + ["Other biomes", f"No confident call (score < {TAU:g})"]
counts_b = list(show.n_shallow_confident) + [int(rest.n_shallow_confident.sum()), 0]
y = np.arange(len(labels_b))[::-1]
fig, (axl, axr) = fixed_axes([5.3, 2.5], gap=0.3, sharey=True)  # bars 2/3, F1 1/2 of the first layout
axl.barh(y[:-1], counts_b[:-1], color=GREYS[1], height=0.7)
axl.barh(y[-1], n_low, color=GREYS[3], height=0.7)
xmax = max(max(counts_b), n_low) * 1.25
for yy, c in zip(y[:-1], counts_b[:-1]):
    axl.text(c + xmax * 0.01, yy, f"{c:,}", va="center", fontsize=FS_SMALL, color="0.3")
axl.text(n_low + xmax * 0.01, y[-1], f"{n_low:,}", va="center", fontsize=FS_SMALL, color="0.3")
axl.set_xlim(0, xmax)
axl.xaxis.set_major_locator(matplotlib.ticker.MultipleLocator(2000))
axl.set_yticks(y, labels_b, fontsize=FS_TICK)
axl.set_xlabel("Shallow-study samples", fontsize=FS_LABEL)
for i, (yy, r) in enumerate(zip(y, prec_rows)):
    if np.isnan(r["f1"]):
        continue
    col = GREYS[1] if i == len(prec_rows) - 1 else BLUE  # discarded calls in grey, like their bar
    axr.plot([r["f1_lo"], r["f1_hi"]], [yy, yy], color=col, alpha=0.45, lw=2.5, solid_capstyle="round")
    axr.plot(r["f1"], yy, "o", color=col, ms=PT_SIZE(r["curated_n"]), mec="white", mew=1.5, zorder=3)
from matplotlib.lines import Line2D  # noqa: E402
axr.legend(handles=[Line2D([], [], ls="", marker="o", color=BLUE, mec="white", ms=PT_SIZE(n), label=f"{n}")
                    for n in (5, 20, 60)], title="Curated samples", loc="upper center",
           bbox_to_anchor=(0.5, -0.24), ncol=3, frameon=False, fontsize=FS_SMALL, title_fontsize=FS_SMALL,
           handletextpad=0.2, columnspacing=1.0)
axr.set_xlim(-0.03, 1.03)
axr.set_xticks([0, 0.5, 1], ["0", "0.5", "1"])
axr.set_xticks([0.25, 0.75], minor=True)
axr.grid(axis="x", which="minor", ls="--", alpha=0.5)
axr.set_xlabel("F1 score\n(curated samples)", fontsize=FS_LABEL)
axr.grid(axis="x", ls="--", alpha=0.5)
axr.tick_params(axis="y", length=0, labelleft=False)
save(fig, "Figure_3b_confident_reannotation")

# ---------- supplementary: old 3b with confident calls only
print("\nsupplementary: deep-biome gain:")
f1_conf = per_term_f1(cur.truth, np.where(cur.score >= TAU, cur.pred, "root"))
gain = gain_table(conf.pred, f1_conf)
gain["eligible"] = (gain.curated_support >= MIN_SUPPORT) & (gain.n_updated > 100) & (gain["pct_change"] > 0)
gain.to_csv(SUP / f"Supp_Fig3_deep_biome_gain{SUFFIX}.tsv", sep="\t", index=False)
plot_c = gain[gain.eligible].head(5)
print(gain.head(12)[["term", "n_previous", "n_updated", "pct_change", "f1", "curated_support", "eligible"]].to_string(index=False))
fig, ax = plt.subplots(figsize=(8, 7))
xs = np.arange(len(plot_c))
ax.bar(xs, plot_c["pct_change"], color=GREYS[1], width=0.7, zorder=2)
for x_, r in zip(xs, plot_c.itertuples()):
    ax.text(x_, r.pct_change + 1.5, f"{r.n_previous:,}→\n{r.n_updated:,}", ha="center", va="bottom", fontsize=13, color="0.3")
ax.set_xticks(xs, [t.replace("_", " ") for t in plot_c.term], rotation=40, ha="right")
ax.set_ylim(0, np.ceil(plot_c["pct_change"].max() / 10) * 10 + 15)
ax.set_ylabel("Increase in samples (%)")
ax.set_title(f"Confident calls added to deep-biome counts\n(F1 ≥ 0.7, ≥ {MIN_SUPPORT} curated samples)", fontsize=18, loc="left")
ax.grid(axis="y", ls="--", alpha=0.5, zorder=0)
save(fig, "Supp_Fig3_deep_biome_gain")

# ---------- supplementary: example projects as bars
print("\nsupplementary: example projects:")
rows_d = []
fig, axes = plt.subplots(len(FIG3C_PROJECTS), 1, figsize=(12, 3.0 * len(FIG3C_PROJECTS)), squeeze=False)
for ax, prj in zip(axes[:, 0], FIG3C_PROJECTS):
    d = shallow[shallow.study_primary_accession == prj]
    vc = d[d.confident].pred.value_counts()
    top_ = vc.head(5)
    items = [(label(t), int(n), GREYS[1]) for t, n in top_.items()]
    if len(vc) > 5:
        items.append((f"Other ({len(vc) - 5} term{'s' if len(vc) > 6 else ''})", int(vc.iloc[5:].sum()), GREYS[2]))
    low = d[~d.confident]
    nb = int((low.pred == BAC).sum())
    items.append((f"No confident call", len(low), GREYS[3]))
    for t, n in vc.items():
        rows_d.append({"project": prj, "term": t, "n": int(n), "confident": True})
    rows_d.append({"project": prj, "term": NO_CALL, "n": len(low), "confident": False, "of_which_bacterial": nb})
    yy = np.arange(len(items))[::-1]
    ax.barh(yy, [i[1] for i in items], color=[i[2] for i in items], height=0.7)
    if nb:
        ax.barh(yy[-1], nb, left=len(low) - nb, color=GREYS[3], hatch="//", edgecolor=GREYS[1], lw=0, height=0.7,
                label="of which Host-associated : Microbial : Bacteria")
        if ax is axes[0, 0]:
            ax.legend(loc="center right", fontsize=12, frameon=False)
    ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
    for y_, it in zip(yy, items):
        ax.text(it[1] + max(1, len(d)) * 0.01, y_, f"{it[1]:,}", va="center", fontsize=13, color="0.3")
    ax.set_yticks(yy, [i[0] for i in items], fontsize=13)
    ax.tick_params(axis="x", labelsize=13)
    ax.set_xlim(0, max(i[1] for i in items) * 1.15 + 1)
    ax.set_title(f"{prj}  (n={len(d):,})", fontsize=16, loc="left")
    note(f"{prj}: confident / no call / bacterial", f"{len(d) - len(low)} / {len(low)} / {nb}")
axes[-1, 0].set_xlabel("Samples", fontsize=16)
fig.tight_layout()
save(fig, "Supp_Fig3_example_projects")
pd.DataFrame(rows_d).to_csv(SUP / f"Supp_Fig3_example_projects{SUFFIX}.tsv", sep="\t", index=False)

note("threshold TAU", TAU)
pd.DataFrame(summary).to_csv(SUP / f"Figure_3_summary{SUFFIX}.tsv", sep="\t", index=False)
print("written", SUP / f"Figure_3_summary{SUFFIX}.tsv")

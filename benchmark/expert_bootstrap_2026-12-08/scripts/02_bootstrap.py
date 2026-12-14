#!/usr/bin/env python
"""Study-level (cluster) bootstrap and sample-level sensitivity bootstrap.

Run from the repository root after 01_point_estimates.py:
    python benchmark/expert_bootstrap_2026-12-08/scripts/02_bootstrap.py [--reps 1000] [--seed 20261208]

Design
- Each replicate draws the studies of an evaluation set with replacement (as many
  draws as there are studies) and includes every sample of a drawn study as many
  times as the study was drawn. This is done with integer sample weights (the
  multiplicities), which is identical to duplicating rows for both metrics.
- The pair metric and CAFA have different evaluation sets (4,468 / 87 studies and
  5,268 / 91 studies), so each gets its own study draws. Within a metric the SAME
  draws are used for every method, so the method comparisons are paired.
- Sample-level sensitivity bootstrap: the same, but resampling samples.
- Random streams: numpy SeedSequence(seed).spawn(4) ->
  [pair/study, cafa/study, pair/sample, cafa/sample]. The draws are saved.

Outputs (benchmark/expert_bootstrap_2026-12-08/):
    pair_metrics_ci.csv, cafa_metrics_ci.csv, paired_differences.csv,
    per_biome_pair_f1_ci.csv, sample_vs_study_bootstrap.csv,
    intermediate/bootstrap_replicates.csv.gz, intermediate/bootstrap_draws.npz
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

C.ensure_hash_seed()

ap = argparse.ArgumentParser()
ap.add_argument("--reps", type=int, default=1000)
ap.add_argument("--seed", type=int, default=20261208)
args = ap.parse_args()
B = args.reps

OUT = C.OUT
INTER = OUT / "intermediate"
point = json.loads((INTER / "point_estimates.json").read_text())

# ------------------------------------------------------------------ inputs
pair_df = pd.read_csv(INTER / "pair_eval_table.tsv", sep="\t")
pair_df_chk, _, meta = C.load_pair_data()
assert pair_df_chk.equals(pair_df), "pair table differs from a fresh rebuild (hash seed?)"
y_true = pair_df["y_true"].to_numpy()
labels_all = sorted(set(y_true))

npz = np.load(INTER / "cafa_per_sample.npz", allow_pickle=False)
cafa_ids = npz["ids"]
cafa = {m: (npz[f"{m}__has"], npz[f"{m}__prec"], npz[f"{m}__rec"]) for m in C.METHODS}
s2study = dict(zip(meta.sample_accession, meta.study_accession))
cafa_study = np.array([s2study[s] for s in cafa_ids])


def study_index(studies):
    uniq = np.array(sorted(set(studies)))
    return uniq, np.searchsorted(uniq, studies)


pair_studies, pair_sidx = study_index(pair_df["study"].to_numpy())
cafa_studies, cafa_sidx = study_index(cafa_study)

ss = np.random.SeedSequence(args.seed).spawn(4)
rngs = dict(zip(["pair_study", "cafa_study", "pair_sample", "cafa_sample"],
                [np.random.default_rng(s) for s in ss]))


def draw_weights(rng, n_units, unit_of_sample):
    """B x n_samples integer weights from B resamples of `n_units` units."""
    counts = np.stack([np.bincount(rng.integers(0, n_units, n_units), minlength=n_units)
                       for _ in range(B)])
    return counts[:, unit_of_sample], counts


n_pair, n_cafa = len(pair_df), len(cafa_ids)
W = {}
W["pair_study"], pair_study_counts = draw_weights(rngs["pair_study"], len(pair_studies), pair_sidx)
W["cafa_study"], cafa_study_counts = draw_weights(rngs["cafa_study"], len(cafa_studies), cafa_sidx)
W["pair_sample"], _ = draw_weights(rngs["pair_sample"], n_pair, np.arange(n_pair))
W["cafa_sample"], _ = draw_weights(rngs["cafa_sample"], n_cafa, np.arange(n_cafa))
np.savez_compressed(INTER / "bootstrap_draws.npz", seed=args.seed, reps=B,
                    pair_studies=pair_studies.astype(str), pair_study_counts=pair_study_counts,
                    cafa_studies=cafa_studies.astype(str), cafa_study_counts=cafa_study_counts)

# ------------------------------------------------------------------ replicates
rows = []          # long table: scheme, family, method, metric, rep, value
perclass = {m: np.full((B, len(labels_all)), np.nan) for m in C.METHODS}
for scheme in ("study", "sample"):
    Wp, Wc = W[f"pair_{scheme}"], W[f"cafa_{scheme}"]
    for b in range(B):
        for m in C.METHODS:
            y_pred = pair_df[m].to_numpy()
            p, r, f = C.pair_macro(y_true, y_pred, Wp[b])
            rows += [(scheme, "pair", m, "precision", b, p), (scheme, "pair", m, "recall", b, r),
                     (scheme, "pair", m, "f1", b, f)]
            if scheme == "study":
                perclass[m][b] = C.pair_per_class_f1(y_true, y_pred, labels_all, Wp[b])
            pr, rc, fm, tau = C.cafa_fmax(*cafa[m], weights=Wc[b])
            rows += [(scheme, "cafa", m, "precision", b, pr), (scheme, "cafa", m, "recall", b, rc),
                     (scheme, "cafa", m, "fmax", b, fm), (scheme, "cafa", m, "tau_at_fmax", b, tau)]
        if (b + 1) % 100 == 0:
            print(f"{scheme}: {b + 1}/{B}", flush=True)
reps = pd.DataFrame(rows, columns=["scheme", "family", "method", "metric", "rep", "value"])
reps.to_csv(INTER / "bootstrap_replicates.csv.gz", index=False)


# ------------------------------------------------------------------ summaries
def summarise(v):
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    return {"ci_low": np.percentile(v, 2.5), "ci_high": np.percentile(v, 97.5),
            "boot_se": v.std(ddof=1), "boot_mean": v.mean(), "n_reps": len(v)}


def ci_table(family, scheme):
    out = []
    sub = reps[(reps.family == family) & (reps.scheme == scheme)]
    for (m, metric), g in sub.groupby(["method", "metric"], sort=False):
        out.append({"method": m, "method_label": C.METHODS[m], "metric": metric,
                    "point": point[family][m][metric if metric != "tau_at_fmax" else "tau"],
                    **summarise(g.sort_values("rep").value), "bootstrap": f"{scheme}-level",
                    "n_eval_samples": n_pair if family == "pair" else n_cafa,
                    "n_eval_studies": len(pair_studies) if family == "pair" else len(cafa_studies)})
    return pd.DataFrame(out)


pair_ci = ci_table("pair", "study")
cafa_ci = ci_table("cafa", "study")
pair_ci.to_csv(OUT / "pair_metrics_ci.csv", index=False, float_format="%.4f")
cafa_ci.to_csv(OUT / "cafa_metrics_ci.csv", index=False, float_format="%.4f")

# paired differences (study-level draws, same draws for every method)
diff_rows = []
for family, metrics in (("pair", ["precision", "recall", "f1"]),
                        ("cafa", ["precision", "recall", "fmax"])):
    sub = reps[(reps.family == family) & (reps.scheme == "study")]
    piv = {mt: sub[sub.metric == mt].pivot(index="rep", columns="method", values="value")
           for mt in metrics}
    for a, bm in C.PAIRS:
        for mt in metrics:
            d = (piv[mt][a] - piv[mt][bm]).to_numpy()
            p_le, p_ge = np.mean(d <= 0), np.mean(d >= 0)
            p = min(1.0, 2 * min(p_le, p_ge))
            lo, hi = np.percentile(d, [2.5, 97.5])
            diff_rows.append({
                "family": family, "metric": mt, "method_a": a, "method_b": bm,
                "comparison": f"{C.METHODS[a]} minus {C.METHODS[bm]}",
                "point_diff": point[family][a][mt] - point[family][bm][mt],
                "mean_diff": d.mean(), "ci_low": lo, "ci_high": hi, "boot_se": d.std(ddof=1),
                "p_boot_two_sided": p,
                "p_report": f"<{1 / B:.3f}" if p == 0 else f"{p:.3f}",
                "ci_excludes_zero": bool(lo > 0 or hi < 0), "n_reps": B})
pd.DataFrame(diff_rows).to_csv(OUT / "paired_differences.csv", index=False, float_format="%.4f")

# per-biome-pair F1 (study-level)
pc_rows = []
for m in C.METHODS:
    f1_point = C.pair_per_class_f1(y_true, pair_df[m].to_numpy(), labels_all)
    for j, lab in enumerate(labels_all):
        g = pair_df[pair_df.y_true == lab]
        s = summarise(perclass[m][:, j])
        pc_rows.append({"method": m, "method_label": C.METHODS[m], "biome_pair": lab,
                        "n_samples": len(g), "n_studies": g.study.nunique(),
                        "f1_point": f1_point[j], "ci_low": s["ci_low"], "ci_high": s["ci_high"],
                        "boot_se": s["boot_se"], "n_reps_with_pair": s["n_reps"]})
pd.DataFrame(pc_rows).to_csv(OUT / "per_biome_pair_f1_ci.csv", index=False, float_format="%.4f")

# sample-level vs study-level
cmp_rows = []
for family in ("pair", "cafa"):
    st, sa = ci_table(family, "study"), ci_table(family, "sample")
    for (_, r1), (_, r2) in zip(st.iterrows(), sa.iterrows()):
        assert (r1.method, r1.metric) == (r2.method, r2.metric)
        if r1.metric == "tau_at_fmax":
            continue
        cmp_rows.append({"family": family, "method": r1.method, "method_label": r1.method_label,
                         "metric": r1.metric, "point": r1.point,
                         "study_ci_low": r1.ci_low, "study_ci_high": r1.ci_high, "study_se": r1.boot_se,
                         "sample_ci_low": r2.ci_low, "sample_ci_high": r2.ci_high, "sample_se": r2.boot_se,
                         "width_ratio_study_over_sample":
                             (r1.ci_high - r1.ci_low) / (r2.ci_high - r2.ci_low)})
pd.DataFrame(cmp_rows).to_csv(OUT / "sample_vs_study_bootstrap.csv", index=False, float_format="%.4f")
print("done")

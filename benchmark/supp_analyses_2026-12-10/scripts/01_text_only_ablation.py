#!/usr/bin/env python
"""Text-only ablation on the benchmark (Supplementary Table 2): the built-in text model of
Trapiche v1.1.5 scored like the other methods, on the same samples and bootstrap draws.

Text-only prediction per sample: the highest-probability label of `text_predictions` (the text
output Trapiche uses as its constraint, after the sample-over-study heuristic) from the v1.1.5
benchmark run, with that probability as the score. Every sample of both evaluation sets has one,
so the sets are unchanged (pair 4,459 / 87; CAFA 5,244 / 91).

Uses the v1.1.5 analysis (BENCH_ANALYSIS=v115): its pair table, CAFA ground truth, per-sample
CAFA terms and saved study-level draws (seed 20261208). Replicates of the other methods are
recomputed from the same draws and checked against the stored ones before differences are taken.
Run from the repo root:  PYTHONHASHSEED=0 python benchmark/supp_analyses_2026-12-10/scripts/01_text_only_ablation.py
Outputs in benchmark/supp_analyses_2026-12-10/text_only/.
"""
import json, os, sys
from pathlib import Path
import numpy as np
import pandas as pd

os.environ["BENCH_ANALYSIS"] = "v115"
sys.path.insert(0, "benchmark/expert_bootstrap_2026-12-08/scripts")
import common as C  # noqa: E402

C.ensure_hash_seed()
A = Path("benchmark/v1.1.5_rerun_2026-12-10/analysis")
OUT = Path("benchmark/supp_analyses_2026-12-10/text_only")
OUT.mkdir(parents=True, exist_ok=True)
TXT = "trapiche_text"
norm = lambda t: t.lower().replace(" ", "_").replace("-", "_")

tp = json.loads((A / "inputs/trapiche_text_predictions_v1.1.5.json").read_text())
amap = json.loads(C.AMND_ID_MAP.read_text())
top = {s: max(d["text_predictions"], key=d["text_predictions"].get) for s, d in tp.items() if d["text_predictions"]}
pred = {s: (norm(l), tp[s]["text_predictions"][l]) for s, l in top.items()}

# ---- pair metric
pair = pd.read_csv(A / "intermediate/pair_eval_table.tsv", sep="\t")
mi = {k: C.get_matching_minimal_info_terms(k, C.build_keep_terms(amap)) for k in amap}
pair[TXT] = [mi[pred[s][0]].capitalize() for s in pair["sample"]]
y_true = pair["y_true"].to_numpy()

# ---- CAFA: prediction file in the same format as the other methods
cafa_gt_ids = [l.split("\t")[0] for l in C.CAFA_GT.read_text().splitlines()]
pf = OUT / f"{TXT}_predictions_amnd_obo.txt"
pf.write_text("\n".join(f"{s}\t{amap[pred[s][0]]}\t{pred[s][1]}" for s in cafa_gt_ids))
ids, has, prec, rec, _, _ = C.cafa_per_sample(pf)
npz = np.load(A / "intermediate/cafa_per_sample.npz", allow_pickle=False)
assert list(ids) == list(npz["ids"]), "CAFA sample order differs"
cafa = {m: (npz[f"{m}__has"], npz[f"{m}__prec"], npz[f"{m}__rec"]) for m in C.METHODS}
cafa[TXT] = (has, prec, rec)

# ---- study-level draws saved by the v1.1.5 analysis
meta = pd.read_csv(C.METADATA_TSV, sep="\t")
s2study = dict(zip(meta.sample_accession, meta.study_accession))
d = np.load(A / "intermediate/bootstrap_draws.npz")
Wp = d["pair_study_counts"][:, np.searchsorted(d["pair_studies"], pair["study"].to_numpy())]
Wc = d["cafa_study_counts"][:, np.searchsorted(d["cafa_studies"], np.array([s2study[s] for s in ids]))]
B = Wp.shape[0]

methods = list(C.METHODS) + [TXT]
labels = {**C.METHODS, TXT: "Trapiche (text only)"}
point, reps = {}, {}
for m in methods:
    yp = pair[m].to_numpy()
    point[("pair", m)] = C.pair_macro(y_true, yp)
    point[("cafa", m)] = C.cafa_fmax(*cafa[m])[:3]
    reps[("pair", m)] = np.array([C.pair_macro(y_true, yp, Wp[b]) for b in range(B)])
    reps[("cafa", m)] = np.array([C.cafa_fmax(*cafa[m], weights=Wc[b])[:3] for b in range(B)])

# check: recomputed replicates of the existing methods equal the stored ones
stored = pd.read_csv(A / "intermediate/bootstrap_replicates.csv.gz")
stored = stored[stored.scheme == "study"]
for m in C.METHODS:
    for fam, mets in (("pair", ["precision", "recall", "f1"]), ("cafa", ["precision", "recall", "fmax"])):
        for j, mt in enumerate(mets):
            v = stored[(stored.family == fam) & (stored.method == m) & (stored.metric == mt)].sort_values("rep").value.to_numpy()
            assert np.allclose(v, reps[(fam, m)][:, j], equal_nan=True), (fam, m, mt)
print("stored replicates reproduced for", list(C.METHODS))

rows, drows = [], []
for fam, mets in (("pair", ["precision", "recall", "f1"]), ("cafa", ["precision", "recall", "fmax"])):
    for m in methods:
        for j, mt in enumerate(mets):
            v = reps[(fam, m)][:, j]; v = v[np.isfinite(v)]
            rows.append(dict(evaluation=fam, method=m, method_label=labels[m], metric=mt, point=point[(fam, m)][j],
                             ci_low=np.percentile(v, 2.5), ci_high=np.percentile(v, 97.5), n_reps=len(v)))
    for b in [m for m in methods if m != TXT]:
        for j, mt in enumerate(mets):
            dd = reps[(fam, TXT)][:, j] - reps[(fam, b)][:, j]
            dd = dd[np.isfinite(dd)]
            p = min(1.0, 2 * min(np.mean(dd <= 0), np.mean(dd >= 0)))
            drows.append(dict(evaluation=fam, metric=mt, comparison=f"{labels[TXT]} minus {labels[b]}",
                              point_diff=point[(fam, TXT)][j] - point[(fam, b)][j],
                              ci_low=np.percentile(dd, 2.5), ci_high=np.percentile(dd, 97.5), p_boot_two_sided=p))
ci = pd.DataFrame(rows); diffs = pd.DataFrame(drows)
ci.to_csv(OUT / "text_only_metrics_ci.csv", index=False, float_format="%.4f")
diffs.to_csv(OUT / "text_only_paired_differences.csv", index=False, float_format="%.4f")
pair[["sample", "study", "y_true", TXT]].to_csv(OUT / "text_only_pair_predictions.tsv", sep="\t", index=False)
dep = pd.Series([len(top[s].split(":")) for s in pair["sample"]]).value_counts().sort_index()
(OUT / "text_only_summary.json").write_text(json.dumps({
    "n_pair": len(pair), "n_cafa": len(ids),
    "pair_prediction_categories": pair[TXT].value_counts().to_dict(),
    "pair_set_top_label_depth_counts": {int(k): int(v) for k, v in dep.items()}}, indent=2))
print(ci.to_string(index=False)); print(diffs.to_string(index=False))
print(pair[TXT].value_counts().head(8).to_string())

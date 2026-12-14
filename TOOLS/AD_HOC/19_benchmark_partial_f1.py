#!/usr/bin/env python
"""Figure 3a's F1 score on the Figure 2 benchmark, for the comparison quoted in the Results and Discussion.

Metric as in TOOLS/AD_HOC/16_figure3_confident_calls.py: each sample is scored on the terms of its
Figure 2a biome pair (TOOLS/AD_HOC/fig3_pairs.py, amended ontology), the Type matching only when the
Category does; precision and recall are averaged over samples and F1 is their harmonic mean. No score threshold.
Runs with PYTHONHASHSEED=0, as Figure 2 (re-executes itself).
Samples, GOLD lineages and study bootstrap replicates are Figure 2's own (four_methods analysis):
the 4,459-sample pair evaluation table and the saved study resampling counts (seed 20261208).

    python TOOLS/AD_HOC/19_benchmark_partial_f1.py      (from the repo root)
Writes MATERIAL/SUPPLEMENTARY_MATERIAL/Benchmark_partial_f1_v1.1.3.tsv
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, "TOOLS/AD_HOC")
sys.path.insert(0, "benchmark/expert_bootstrap_2026-12-08/scripts")
import common as C  # noqa: E402
C.ensure_hash_seed()
import fig3_pairs as FP  # noqa: E402

D = Path("benchmark/expert_bootstrap_2026-12-08/four_methods")
t = pd.read_csv(D / "intermediate/pair_eval_table.tsv", sep="\t")
assert len(t) == 4459 and t.study.nunique() == 87
npz = np.load(D / "intermediate/bootstrap_draws.npz")
studies, counts = npz["pair_studies"], npz["pair_study_counts"]
sidx = np.searchsorted(studies, t.study.astype(str).values)
assert (studies[sidx] == t.study.astype(str).values).all()
W = counts[:, sidx]  # Figure 2's replicates, per sample
d = json.loads((D / "inputs/compiled_predictions_with_expert.json").read_text())
gt, pg = d["ground_truth"]["AMND"], d["predictions"]["AMND"]
truth = {s: FP.pair_of(gt[s][0], True) for s in t["sample"]}
assert all(truth.values())  # Figure 2 kept only samples whose reference reaches a pair
assert all(truth[s].capitalize() == y for s, y in zip(t["sample"], t.y_true))  # same pairs as Figure 2


def partial_pr(s, pred):
    return FP.pair_pr(truth[s], FP.pair_of(pred))

rows = []
for m, name in [("trapiche_full", "Trapiche (taxonomy + text)"), ("trapiche_taxo", "Trapiche (taxonomy)"), ("expert_0.5", "EXPERT")]:
    pr = np.array([partial_pr(s, pg[m][s][0]) for s in t["sample"]])
    pb, rb = (W @ pr[:, 0]) / W.sum(1), (W @ pr[:, 1]) / W.sum(1)
    fb = 2 * pb * rb / (pb + rb)
    p, r = pr.mean(0)
    q = lambda x: (np.percentile(x, 2.5), np.percentile(x, 97.5))  # noqa: E731
    rows.append({"method": name, "n_samples": len(t), "n_studies": t.study.nunique(), "precision": p, "recall": r,
                 "f1": 2 * p * r / (p + r), "precision_lo": q(pb)[0], "precision_hi": q(pb)[1],
                 "recall_lo": q(rb)[0], "recall_hi": q(rb)[1], "f1_lo": q(fb)[0], "f1_hi": q(fb)[1]})
out = pd.DataFrame(rows)
out.to_csv("MATERIAL/SUPPLEMENTARY_MATERIAL/Benchmark_partial_f1_v1.1.3.tsv", sep="\t", index=False)
print(out[["method", "precision", "recall", "f1", "f1_lo", "f1_hi"]].round(2).to_string(index=False))

#!/usr/bin/env python
"""Source data for Figure 2b (right): CAFA precision-recall curves of the four benchmark methods,
exactly as drawn by benchmark/expert_bootstrap_2026-12-08/scripts/04_figures.py (pr_curve), from the
v1.1.5 rerun's per-sample CAFA values. Run from the repo root with BENCH_ANALYSIS=v115 PYTHONHASHSEED=0."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, "benchmark/expert_bootstrap_2026-12-08/scripts")
import common as C  # noqa: E402
C.ensure_hash_seed()
npz = np.load(C.OUT / "intermediate" / "cafa_per_sample.npz")
rows = []
for m in C.METHODS:
    pr, rc, f, cov = C.cafa_curve(npz[f"{m}__has"], npz[f"{m}__prec"], npz[f"{m}__rec"])
    d = pd.DataFrame({"tau": C.TAU, "precision": pr, "recall": rc, "f1": f, "coverage": cov})
    d = d[(d.coverage > 0) & (d.coverage >= 0.3)].copy()
    d["precision_plotted"] = d.precision.cummax()
    d.insert(0, "method", C.METHOD_LABELS.get(m, m) if hasattr(C, "METHOD_LABELS") else m)
    rows.append(d)
out = Path("benchmark/supp_analyses_2026-12-10/source_data/figure2b_cafa_pr_curves.tsv")
pd.concat(rows).to_csv(out, sep="\t", index=False, float_format="%.6f")
print(out, pd.concat(rows).groupby("method").f1.max().round(3).to_dict())

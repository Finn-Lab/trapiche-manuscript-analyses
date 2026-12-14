#!/usr/bin/env python
"""Per-sample comparison of the old benchmark Trapiche predictions (2025-11-07 run, committed in
four_methods/inputs/compiled_predictions_with_expert.json) with the v1.1.5 rerun, on the AMND
lineages: same lineage, and score difference when the lineage is the same.
Writes analysis/benchmark_old_vs_v1.1.5_predictions.csv (summary) from the repo root."""
import json
from pathlib import Path
import pandas as pd

old = json.loads(Path("benchmark/expert_bootstrap_2026-12-08/four_methods/inputs/compiled_predictions_with_expert.json").read_text())["predictions"]["AMND"]
new = json.loads(Path("benchmark/v1.1.5_rerun_2026-12-10/analysis/inputs/compiled_predictions_v1.1.5.json").read_text())["predictions"]["AMND"]
rows = []
for m in ("trapiche_taxo", "trapiche_full"):
    o, n = old[m], new[m]
    both = o.keys() & n.keys()
    same = [s for s in both if o[s][0] == n[s][0]]
    d = [abs(o[s][1] - n[s][1]) for s in same]
    rows.append(dict(method=m, n_old=len(o), n_new=len(n), n_both=len(both), same_lineage=len(same),
                     different_lineage=len(both) - len(same), max_abs_score_diff_same_lineage=max(d) if d else None,
                     n_score_identical=sum(x == 0 for x in d)))
df = pd.DataFrame(rows)
df.to_csv("benchmark/v1.1.5_rerun_2026-12-10/analysis/benchmark_old_vs_v1.1.5_predictions.csv", index=False)
print(df.to_string(index=False))

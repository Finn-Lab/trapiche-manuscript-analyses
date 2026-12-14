#!/usr/bin/env python
"""How much the pair-metric point estimates depend on PYTHONHASHSEED.

The notebook's get_matching_minimal_info_terms() returns list(matches)[0] from a
set of strings. 53 amended lineages match two or more Category:Type pairs (e.g.
...:freshwater:lentic -> aquatic:freshwater and aquatic:lentic), so which pair a
sample is collapsed to depends on Python's per-process string hash seed. The
evaluation subset itself does not change ("Partial" is decided before the pick).

Run from the repo root:
    python benchmark/expert_bootstrap_2026-12-08/scripts/03_hashseed_sensitivity.py [--n-seeds 100]
Writes hashseed_sensitivity.csv (per seed) and hashseed_sensitivity_summary.csv.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C  # noqa: E402

OUT = C.OUT

WORKER = f"""
import sys, json; sys.path.insert(0, {str(HERE)!r})
import common as C
df, _, _ = C.load_pair_data()
res = {{"n": len(df)}}
for m in C.METHODS:
    res[m] = C.pair_macro(df.y_true.to_numpy(), df[m].to_numpy())
print(json.dumps(res))
"""

ap = argparse.ArgumentParser()
ap.add_argument("--n-seeds", type=int, default=100)
n_seeds = ap.parse_args().n_seeds

rows = []
for seed in range(n_seeds):
    env = dict(os.environ, PYTHONHASHSEED=str(seed))
    out = subprocess.run([sys.executable, "-c", WORKER], env=env, check=True,
                         capture_output=True, text=True).stdout
    res = json.loads(out.strip().splitlines()[-1])
    for m, v in res.items():
        if m == "n":
            continue
        rows.append({"hash_seed": seed, "n_samples": res["n"], "method": m,
                     "precision": v[0], "recall": v[1], "f1": v[2]})
df = pd.DataFrame(rows)
df.to_csv(OUT / "hashseed_sensitivity.csv", index=False, float_format="%.4f")

summ = (df.melt(id_vars=["hash_seed", "method"], value_vars=["precision", "recall", "f1"],
                var_name="metric")
          .groupby(["method", "metric"]).value
          .agg(["min", "median", "max", "std"]).reset_index())
primary = df[df.hash_seed == 0].melt(id_vars="method", value_vars=["precision", "recall", "f1"],
                                     var_name="metric", value_name="primary_seed0")
summ = summ.merge(primary, on=["method", "metric"])
# Do the method rankings / signs of the differences ever change?
wide = df.pivot(index="hash_seed", columns="method", values="f1")
summ.attrs = {}
signs = {
    "full_gt_taxo": bool((wide.trapiche_full > wide.trapiche_taxo).all()),
    "taxo_gt_onn4mst": bool((wide.trapiche_taxo > wide["onn4mst_0.5"]).all()),
    "full_gt_onn4mst": bool((wide.trapiche_full > wide["onn4mst_0.5"]).all()),
}
summ.to_csv(OUT / "hashseed_sensitivity_summary.csv", index=False, float_format="%.4f")
print(summ.to_string())
print("F1 ordering identical in every seed:", signs)

#!/usr/bin/env python
"""Pick EXPERT's threshold the way ONN4MST's was picked: best CAFA Fmax.

The notebook uses ONN4MST at threshold 0.5 "because it's the best according to CAFA
eval" (cells 51/68), i.e. the highest Fmax among the -1/0.1/0.5 variants. We apply
the same rule to EXPERT on the four-method CAFA set, with the cafa_eval defaults.
Writes four_methods/inputs/expert_threshold_choice.csv and prints the chosen key.
"""
from pathlib import Path

from cafaeval.evaluation import cafa_eval

base = Path("benchmark/expert_bootstrap_2026-12-08/four_methods/inputs/OBO_FORMAT_FILES")
df, best = cafa_eval("DATA/trapiche_amendments.obo", str(base / "AMND"),
                     str(base / "trapiche_ground_truth_amnd_obo.txt"))
b = best["f"].reset_index()
b = b[b.filename.str.startswith(("expert_", "onn4mst_"))][["filename", "tau", "pr", "rc", "f", "cov"]]
b.to_csv(base.parent / "expert_threshold_choice.csv", index=False, float_format="%.4f")
print(b.to_string(index=False))
e = b[b.filename.str.startswith("expert_")].sort_values("f", ascending=False).iloc[0]
print("CHOSEN", e.filename.replace("_predictions_amnd_obo.txt", ""))

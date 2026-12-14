#!/usr/bin/env python
"""Point estimates, subset counts and checks against the existing analysis.

Run from the repository root:
    python benchmark/expert_bootstrap_2026-12-08/scripts/01_point_estimates.py

Writes to benchmark/expert_bootstrap_2026-12-08/:
    subset_counts.csv
    intermediate/pair_eval_table.tsv      (one row per sample of the pair subset)
    intermediate/cafa_per_sample.npz      (per-sample CAFA terms, per method)
    intermediate/point_estimates.json
    intermediate/cafa_check.tsv           (aggregation vs cafa_eval vs stored results)
The script fails (non-zero exit) if any check fails.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

C.ensure_hash_seed()

OUT = C.OUT
INTER = OUT / "intermediate"
INTER.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- pair metric
pair_df, common_samples, meta = C.load_pair_data()
pair_df.to_csv(INTER / "pair_eval_table.tsv", sep="\t", index=False)
y_true = pair_df["y_true"].to_numpy()

point = {"pair": {}, "cafa": {}}
for m in C.METHODS:
    p, r, f = C.pair_macro(y_true, pair_df[m].to_numpy())
    point["pair"][m] = {"precision": p, "recall": r, "f1": f}
    print(f"pair  {m:15s} P={p:.4f} R={r:.4f} F1={f:.4f}")

# ---------------------------------------------------------------- CAFA metric
arrays = {}
ontologies = gt = None
ids_ref = None
for m, path in C.CAFA_FILES.items():
    ids, has, prec, rec, ontologies, gt = C.cafa_per_sample(path, ontologies, gt)
    if ids_ref is None:
        ids_ref = ids
    assert (ids == ids_ref).all(), "row order differs between methods"
    arrays[m] = (has, prec, rec)
    pr, rc, f, tau = C.cafa_fmax(has, prec, rec)
    point["cafa"][m] = {"precision": pr, "recall": rc, "fmax": f, "tau": tau}
    print(f"cafa  {m:15s} P={pr:.4f} R={rc:.4f} Fmax={f:.4f} tau={tau:.2f}")

np.savez_compressed(
    INTER / "cafa_per_sample.npz", ids=ids_ref.astype(str), tau=C.TAU,
    **{f"{m}__{k}": v for m, arrs in arrays.items() for k, v in zip(("has", "prec", "rec"), arrs)})

# Check 1: weighted aggregation with unit weights == cafaeval.cafa_eval()
from cafaeval.evaluation import cafa_eval  # noqa: E402

df_ce, _ = cafa_eval(str(C.AMND_OBO), str(C.CAFA_PRED_DIR), str(C.CAFA_GT))
df_ce = df_ce.reset_index()
stored = pd.read_csv(C.STORED_CAFA_ALL, sep="\t")
rows, ok = [], True
for m in C.METHODS:
    fn = f"{m}_predictions_amnd_obo.txt"
    pr, rc, f, cov = C.cafa_curve(*arrays[m])
    ours = pd.DataFrame({"tau": np.round(C.TAU, 2), "pr": pr, "rc": rc, "f": f, "cov": cov})
    ours = ours[ours["cov"] > 0]
    ce = df_ce[df_ce.filename == fn].assign(tau=lambda d: d.tau.round(2)).set_index("tau")
    st = stored[stored.filename == fn].assign(tau=lambda d: d.tau.round(2)).set_index("tau")
    for _, r in ours.iterrows():
        t = r.tau
        d_ce = max(abs(r[c] - ce.loc[t, c]) for c in ("pr", "rc", "f"))
        # stored file is rounded to 3 decimals
        d_st = (max(abs(r[c] - st.loc[t, c]) for c in ("pr", "rc", "f"))
                if (C.ANALYSIS == "original" and t in st.index) else np.nan)
        rows.append({"method": m, "tau": t, "max_abs_diff_vs_cafa_eval": d_ce,
                     "max_abs_diff_vs_stored_3dp": d_st})
        if d_ce > 1e-9 or (np.isfinite(d_st) and d_st > 0.0006):
            ok = False
    if len(ours) != len(ce):
        print(f"row count differs for {m}: ours {len(ours)} cafa_eval {len(ce)}")
        ok = False
check = pd.DataFrame(rows)
check.to_csv(INTER / "cafa_check.tsv", sep="\t", index=False)
print("CAFA check: max diff vs cafa_eval =", check.max_abs_diff_vs_cafa_eval.max(),
      "; vs stored (3 dp) =", check.max_abs_diff_vs_stored_3dp.max())

# ---------------------------------------------------------------- subset counts
s2study = dict(zip(meta.sample_accession, meta.study_accession))
d = json.loads(C.COMPILED_JSON.read_text())
ran = set(d["predictions"]["AMND"]["onn4mst_-1"]) | set(d["predictions"]["AMND"]["trapiche_full"])
cafa_ids = list(ids_ref)
counts = [
    ("independent_test_set", len(meta), meta.study_accession.nunique(),
     "all samples in 01.0_unseen_dataset_metadata_and_onn4mst_predictions.tsv"),
    ("with_taxonomy_run", len(ran), len({s2study[s] for s in ran}),
     "samples with an ONN4MST or Trapiche output (also the compute-benchmark set)"),
    ("cafa_eval_set", len(cafa_ids), len({s2study[s] for s in cafa_ids}),
     "non-null top prediction from every method incl. ONN4MST at -1/0.1/0.5 + ground truth; used for CAFA"),
    ("pair_eval_set", len(pair_df), pair_df.study.nunique(),
     "cafa_eval_set minus samples whose ground truth collapses to 'Partial'; used for pair metric"),
    ("manuscript_pair_eval_set", 4422, 87,
     "as reported; NOT reproducible from committed files (text-model prediction file missing)"),
]
if C.ANALYSIS in ("four_methods", "v115"):
    # Adding a method can only remove samples, so everything lost vs the original
    # three-method sets is lost because EXPERT has no non-null prediction for it.
    orig_pair, orig_common, _ = C.load_pair_data(Path("DATA/BENCHMARK/compiled_trapiche_onn4mst_predictions.json"), methods=[])
    lost_pair = set(orig_pair["sample"]) - set(pair_df["sample"])
    lost_cafa = set(orig_common) - set(cafa_ids)
    counts += [
        ("original_3method_pair_eval_set", len(orig_pair), orig_pair.study.nunique(), "three-method pair set (this analysis' original)"),
        ("expert_only_dropouts_pair", len(lost_pair), len({s2study[s] for s in lost_pair}),
         "pair-set samples dropped only because EXPERT has no non-null prediction (studies = studies losing >=1 sample)"),
        ("expert_only_dropouts_cafa", len(lost_cafa), len({s2study[s] for s in lost_cafa}),
         "CAFA-set samples dropped only because of EXPERT"),
    ]
pd.DataFrame(counts, columns=["subset", "n_samples", "n_studies", "definition"]).to_csv(
    OUT / "subset_counts.csv", index=False)

(INTER / "point_estimates.json").write_text(json.dumps(point, indent=2))
if not ok:
    sys.exit("CAFA aggregation check FAILED; see intermediate/cafa_check.tsv")
print("all checks passed")

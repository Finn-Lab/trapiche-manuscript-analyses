#!/usr/bin/env python
"""Compare Trapiche v1.1.5 with v1.1.3 on the MGnify subset chunks (05_run_mgnify_subset.sbatch).

For each prediction field, counts records whose labels (dict keys) are identical and whose
scores are identical, and the largest absolute score difference. community_vector is compared
element-wise. Records are matched on (project_id, sample_id, sample_primary_accession).
Usage: python 06_compare_mgnify.py <V1.1.3 dir with outputs/> <v1.1.5 output dir> <chunk list> <out dir>
Writes mgnify_subset_v113_vs_v115_fields.csv and mgnify_subset_v113_vs_v115_records.csv
(one row per record that differs in any label).
"""
import csv, json, sys
from pathlib import Path

v113, v115, chunk_list, out = sys.argv[1:]
FIELDS = ["final_selected_prediction", "final_selected_prediction_GOLD", "constrained_unambiguous_prediction",
          "raw_unambiguous_prediction", "constrained_top_predictions", "raw_top_predictions",
          "text_predictions", "text_predictions_project", "text_predictions_sample"]
key = lambda r: (r.get("project_id"), r.get("sample_id"), r.get("sample_primary_accession"))
stats = {f: dict(n_both=0, n_missing_one=0, labels_equal=0, scores_equal=0, max_abs_diff=0.0) for f in FIELDS + ["community_vector"]}
diff_rows, n_old, n_new, n_matched = [], 0, 0, 0
for ch in Path(chunk_list).read_text().split():
    old = {key(r): r for r in map(json.loads, open(f"{v113}/outputs/{ch}.trapiche_results.ndjson"))}
    new = {key(r): r for r in map(json.loads, open(f"{v115}/{ch}.trapiche_results_v1.1.5.ndjson"))}
    n_old += len(old); n_new += len(new)
    for k in old.keys() & new.keys():
        n_matched += 1
        a, b = old[k], new[k]
        bad = []
        for f in FIELDS:
            x, y = a.get(f), b.get(f)
            s = stats[f]
            if not x and not y:
                continue
            if not x or not y:
                s["n_missing_one"] += 1; bad.append(f); continue
            s["n_both"] += 1
            if list(x) == list(y):
                s["labels_equal"] += 1
                d = max(abs(x[t] - y[t]) for t in x)
                s["max_abs_diff"] = max(s["max_abs_diff"], d)
                s["scores_equal"] += d == 0
            else:
                bad.append(f)
        x, y = a.get("community_vector"), b.get("community_vector")
        s = stats["community_vector"]
        if x and y:
            s["n_both"] += 1
            d = max(abs(p - q) for p, q in zip(x, y)) if len(x) == len(y) else float("inf")
            s["labels_equal"] += len(x) == len(y); s["scores_equal"] += d == 0
            s["max_abs_diff"] = max(s["max_abs_diff"], d)
        elif x or y:
            s["n_missing_one"] += 1
        if bad:
            diff_rows.append(dict(chunk=ch, project_id=k[0], sample_id=k[1], fields=";".join(bad),
                                  v113_final=json.dumps(a.get("final_selected_prediction")),
                                  v115_final=json.dumps(b.get("final_selected_prediction"))))
Path(out).mkdir(parents=True, exist_ok=True)
with open(f"{out}/mgnify_subset_v113_vs_v115_fields.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["field"] + list(next(iter(stats.values()))))
    for f, s in stats.items(): w.writerow([f] + list(s.values()))
with open(f"{out}/mgnify_subset_v113_vs_v115_records.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["chunk", "project_id", "sample_id", "fields", "v113_final", "v115_final"])
    w.writeheader(); w.writerows(diff_rows)
print(f"records v1.1.3 {n_old}, v1.1.5 {n_new}, matched {n_matched}, records with any label difference {len(diff_rows)}")
for f, s in stats.items(): print(f, s)

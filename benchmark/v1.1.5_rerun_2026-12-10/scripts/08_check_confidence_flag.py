#!/usr/bin/env python
"""Check whether v1.1.3 and v1.1.5 final scores fall on the same side of the 0.01 confidence
threshold for every record of the MGnify subset chunks (and for the 267 curated samples).
Usage: python 08_check_confidence_flag.py <V1.1.3 dir> <v1.1.5 output dir> <chunk list> <curation tsv>"""
import csv, json, sys
from pathlib import Path
v113, v115, lst, cur = sys.argv[1:]
ids = {r["sample_accession"] for r in csv.DictReader(open(cur), delimiter="\t") if r["used_for_f1"] == "yes"}
key = lambda r: (r.get("project_id"), r.get("sample_id"), r.get("sample_primary_accession"))
n = flips = n_cur = flips_cur = 0
for ch in Path(lst).read_text().split():
    old = {key(r): r for r in map(json.loads, open(f"{v113}/outputs/{ch}.trapiche_results.ndjson"))}
    for r in map(json.loads, open(f"{v115}/{ch}.trapiche_results_v1.1.5.ndjson")):
        a, b = old[key(r)].get("final_selected_prediction"), r.get("final_selected_prediction")
        if not a or not b:
            continue
        f = (list(a.values())[0] >= 0.01) != (list(b.values())[0] >= 0.01)
        n += 1; flips += f
        if {r.get("sample_id"), r.get("sample_primary_accession")} & ids:
            n_cur += 1; flips_cur += f
print(f"records {n}, confidence flag differs {flips}; curated records {n_cur}, differs {flips_cur}")

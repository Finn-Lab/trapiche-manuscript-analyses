"""Build matched trapiche inputs for the Fig 3c version comparison.

A = old text + old taxonomy files (as run for the original Figure 3c)
B = new text + new taxonomy files (as run in the v1.1.2 MGnify-all run)
C = old text + new taxonomy files (isolates the taxonomy-file effect)
Every record carries both `taxonomy_files_paths` (read by v1.0.x) and
`sample_taxonomy_paths` (read by v1.1.x).
"""
import ast
import json
from pathlib import Path

OUT = Path("ANALYSIS/FIG3C_VERSION_COMPARISON")


def as_list(x):
    x = ast.literal_eval(x) if isinstance(x, str) else x
    return [str(p) for p in (x or [])]


old = [json.loads(l) for l in open(OUT / "old_results_fig3c.ndjson")]
new = {(r["project_primary_accession"], r["sample_id"]): r for r in map(json.loads, open(OUT / "new_v1.1.2_results_fig3c.ndjson"))}


def rec(pid, sid, proj_text, samp_text, files):
    return {
        "PROJECT_ID": pid, "EXT_SAMPLE_ID": sid, "project_id": pid, "sample_id": sid,
        "project_description_text": proj_text, "sample_description_text": samp_text,
        "taxonomy_files_paths": files, "sample_taxonomy_paths": files,
    }


sets = {"A_old_text_old_files": [], "B_new_text_new_files": [], "C_old_text_new_files": []}
for o in old:  # keep original record order
    k = (o["PROJECT_ID"], o["EXT_SAMPLE_ID"])
    n = new[k]
    sets["A_old_text_old_files"].append(rec(*k, o["project_description_text"], o["sample_description_text"], as_list(o["taxonomy_files_paths"])))
    sets["B_new_text_new_files"].append(rec(*k, n["project_description_text"], n["sample_description_text"], as_list(n["sample_taxonomy_paths"])))
    sets["C_old_text_new_files"].append(rec(*k, o["project_description_text"], o["sample_description_text"], as_list(n["sample_taxonomy_paths"])))

for name, rows in sets.items():
    with open(OUT / "inputs" / f"{name}.ndjson", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(name, len(rows))

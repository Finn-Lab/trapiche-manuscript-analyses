"""Compare Figure 3c predictions across trapiche versions and inputs.

Loads the original Figure 3c outputs (old shallow chunks, v1.1.2 MGnify-all run) and the
version x input matrix produced by 11_run_fig3c_version_matrix.sbatch, and writes:

- per_sample_predictions.tsv   Fig 3c term (GOLD, 4 levels, as in the notebooks) per sample and run
- agreement_matrix.tsv         fraction of samples with the same Fig 3c term, for every pair of runs
- per_project_agreement.tsv    same, per project, for the key comparisons
- per_project_term_counts.tsv  Fig 3c sunburst leaf counts per project and run
- mean_prob_by_term.tsv        mean GOLD score per project/term/run (the sunburst colouring)
"""
import ast
import itertools
import json
from pathlib import Path

import pandas as pd

D = Path("ANALYSIS/FIG3C_VERSION_COMPARISON")
CNIDARIA_FIX = ("root:host_associated:invertebrates:cnidaria", "root:host_associated:cnidaria")


def as_dict(x):
    return ast.literal_eval(x) if isinstance(x, str) else x


def gold4(pred):
    """Figure 3c term: top GOLD prediction trimmed to 4 levels and normalised (as in both notebooks)."""
    pred = as_dict(pred)
    if not pred:
        return None, None
    term, score = next(iter(pred.items()))
    term = ":".join(term.lower().split(":")[:4]).replace(" ", "_").replace("-", "_").replace(*CNIDARIA_FIX)
    return term, float(score)


def text_labels(pred):
    pred = as_dict(pred)
    return "|".join(sorted(pred)) if pred else None


def load(path, pid_key, sid_key):
    rows = {}
    for r in map(json.loads, open(path)):
        term, score = gold4(r.get("final_selected_prediction_GOLD"))
        rows[(r[pid_key], r[sid_key])] = {
            "term": term,
            "score": score,
            "text_sample": text_labels(r.get("text_predictions_sample")),
            "text_combined": text_labels(r.get("text_predictions")),
            "raw_taxo": text_labels(r.get("raw_top_predictions")),
        }
    return rows


runs = {
    "ORIGINAL_old": load(D / "old_results_fig3c.ndjson", "PROJECT_ID", "EXT_SAMPLE_ID"),
    "ORIGINAL_v1.1.2": load(D / "new_v1.1.2_results_fig3c.ndjson", "project_primary_accession", "sample_id"),
}
for f in sorted((D / "outputs").glob("trapiche_*__*.ndjson")):
    name = f.stem.replace("trapiche_", "")
    runs[name] = load(f, "PROJECT_ID", "EXT_SAMPLE_ID")

keys = sorted(runs["ORIGINAL_old"])
records = []
for k in keys:
    rec = {"project": k[0], "sample": k[1]}
    for name, rows in runs.items():
        r = rows.get(k, {})
        for field in ("term", "score", "text_sample", "text_combined", "raw_taxo"):
            rec[f"{name}.{field}"] = r.get(field)
    records.append(rec)
df = pd.DataFrame(records)
df.to_csv(D / "per_sample_predictions.tsv", sep="\t", index=False)

names = list(runs)
agree = pd.DataFrame(index=names, columns=names, dtype=float)
for a, b in itertools.product(names, names):
    agree.loc[a, b] = (df[f"{a}.term"].fillna("NA") == df[f"{b}.term"].fillna("NA")).mean()
agree.round(4).to_csv(D / "agreement_matrix.tsv", sep="\t")

KEY_PAIRS = [
    ("ORIGINAL_old", "ORIGINAL_v1.1.2", "total difference (what the two notebooks show)"),
    ("ORIGINAL_old", "v1.0.3__A_old_text_old_files", "reproduces original with v1.0.3?"),
    ("ORIGINAL_old", "v1.0.4__A_old_text_old_files", "reproduces original with v1.0.4?"),
    ("ORIGINAL_v1.1.2", "v1.1.2__B_new_text_new_files", "reproduces new run?"),
    ("v1.0.3__A_old_text_old_files", "v1.0.4__A_old_text_old_files", "code v1.0.3->v1.0.4, same input"),
    ("v1.0.4__A_old_text_old_files", "v1.1.2__A_old_text_old_files", "code v1.0.4->v1.1.2, old input"),
    ("v1.0.4__B_new_text_new_files", "v1.1.2__B_new_text_new_files", "code v1.0.4->v1.1.2, new input"),
    ("v1.1.2__A_old_text_old_files", "v1.1.2__C_old_text_new_files", "taxonomy files only (v1.1.2)"),
    ("v1.1.2__C_old_text_new_files", "v1.1.2__B_new_text_new_files", "text formatting only (v1.1.2)"),
    ("v1.1.2__A_old_text_old_files", "v1.1.2__B_new_text_new_files", "all input changes (v1.1.2)"),
    ("v1.0.4__A_old_text_old_files", "v1.0.4__B_new_text_new_files", "all input changes (v1.0.4)"),
    ("v1.0.4__A_old_text_old_files", "v1.1.2-candidatus-patched__A_old_text_old_files", "code v1.0.4->v1.1.2 with Candidatus parsing restored"),
    ("v1.1.2__A_old_text_old_files", "v1.1.2-candidatus-patched__A_old_text_old_files", "Candidatus parsing regression only (old input)"),
    ("v1.1.2__B_new_text_new_files", "v1.1.2-candidatus-patched__B_new_text_new_files", "Candidatus parsing regression only (new input)"),
    ("v1.1.2__C_old_text_new_files", "v1.1.2__D_new_proj_text_old_samp_text_new_files", "project text trailing period only"),
    ("v1.1.2__D_new_proj_text_old_samp_text_new_files", "v1.1.2__B_new_text_new_files", "sample text segment order only"),
    ("ORIGINAL_old", "v1.1.2-candidatus-patched__B_new_text_new_files", "original vs v1.1.2 with parsing fixed (remaining = input text)"),
]
pp = []
for a, b, label in KEY_PAIRS:
    if a not in runs or b not in runs:
        continue
    for proj, g in [("ALL", df)] + list(df.groupby("project")):
        pp.append({
            "comparison": label, "run_a": a, "run_b": b, "project": proj, "n": len(g),
            "n_term_changed": int((g[f"{a}.term"].fillna("NA") != g[f"{b}.term"].fillna("NA")).sum()),
            "n_sample_text_labels_changed": int((g[f"{a}.text_sample"].fillna("NA") != g[f"{b}.text_sample"].fillna("NA")).sum()),
            "n_raw_taxo_changed": int((g[f"{a}.raw_taxo"].fillna("NA") != g[f"{b}.raw_taxo"].fillna("NA")).sum()),
        })
pp = pd.DataFrame(pp)
pp.to_csv(D / "per_project_agreement.tsv", sep="\t", index=False)
print(pp[pp.project == "ALL"].to_string(index=False), "\n")

long = []
for name in names:
    long.append(df[["project", f"{name}.term", f"{name}.score"]].rename(columns={f"{name}.term": "term", f"{name}.score": "score"}).assign(run=name))
long = pd.concat(long).dropna(subset=["term"])
counts = long.groupby(["project", "term", "run"]).size().unstack("run", fill_value=0)
counts.to_csv(D / "per_project_term_counts.tsv", sep="\t")
long.groupby(["project", "term", "run"]).score.mean().unstack("run").round(4).to_csv(D / "mean_prob_by_term.tsv", sep="\t")

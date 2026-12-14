#!/usr/bin/env python
"""Build EXPERT's count-matrix input from the MGnify v5 taxonomy files.

Why a conversion step: EXPERT's per-file `convert` mode (no --in-cm) reads each
MGnify OTU table with header=1 and names the sample column after the file's
column header. In MGnify v5 SSU files that header is "SSU_rRNA" for every file,
so sample identity would be lost. We therefore build the count matrix that EXPERT's
documented `--in-cm` mode expects (rows = taxonomy lineage string, columns =
sample IDs, first header cell "Samples", as in EXPERT's data/QueryCM.tsv).

Rows are filtered exactly as EXPERT's own per-file reader does
(expert.src.utils.samples_to_countmatrix): keep rows whose taxonomy contains "k__",
and sum counts per taxonomy string.

Samples with several runs (110 of 6,050): counts are summed over runs, giving one
profile per sample. This is the same input Trapiche receives (all files of a
sample). ONN4MST instead predicted each run and kept the run whose result was read
last.

Input:  DATA/BENCHMARK/01.0_unseen_dataset_taxonomy_files.ndjson (6,050 samples),
        with the files under --taxonomy-root (the archived DATA/BENCHMARK/TAXONOMY_FILES).
Output: <out>/expert_countmatrix.tsv, <out>/expert_input_log.tsv (per sample),
        <out>/expert_input_summary.json

Usage:
  python 01_build_expert_countmatrix.py --taxonomy-root /path/containing/DATA --out DIR
"""
import argparse
import json
from pathlib import Path

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--manifest", default="DATA/BENCHMARK/01.0_unseen_dataset_taxonomy_files.ndjson")
ap.add_argument("--taxonomy-root", required=True,
                help="directory that contains DATA/BENCHMARK/TAXONOMY_FILES")
ap.add_argument("--out", required=True)
args = ap.parse_args()
out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
root = Path(args.taxonomy_root)

cols, log = {}, []
with open(args.manifest) as fh:
    for line in fh:
        r = json.loads(line)
        sid = r["sample_accession"]
        parts = []
        n_rows = n_kept = 0
        reads = reads_kept = 0.0
        for p in r["taxonomy_files_paths"]:
            rel = p[p.index("DATA/BENCHMARK/TAXONOMY_FILES/"):]  # paths were absolute on the old checkout
            df = pd.read_csv(root / rel, sep="\t", header=1)
            # EXPERT's reader: columns[1:3] = (count, taxonomy); keep rows containing 'k__'
            count_col, tax_col = df.columns[1], df.columns[2]
            keep = df[tax_col].astype(str).str.contains("k__")
            n_rows += len(df)
            n_kept += int(keep.sum())
            reads += float(df[count_col].sum())
            reads_kept += float(df.loc[keep, count_col].sum())
            parts.append(df.loc[keep, [tax_col, count_col]].set_axis(["taxonomy", "count"], axis=1))
        merged = pd.concat(parts).groupby("taxonomy")["count"].sum()
        cols[sid] = merged
        log.append({"sample_accession": sid, "study_accession": r["study_accession"],
                    "n_files": len(r["taxonomy_files_paths"]), "n_otu_rows": n_rows,
                    "n_otu_rows_kept": n_kept, "reads": reads, "reads_kept": reads_kept,
                    "n_taxa": len(merged)})

cm = pd.DataFrame(cols).fillna(0)
cm.index.name = "Samples"
cm.to_csv(out / "expert_countmatrix.tsv", sep="\t")
log = pd.DataFrame(log)
log.to_csv(out / "expert_input_log.tsv", sep="\t", index=False)
summary = {
    "n_samples": int(len(log)),
    "n_studies": int(log.study_accession.nunique()),
    "n_samples_multiple_runs": int((log.n_files > 1).sum()),
    "n_files": int(log.n_files.sum()),
    "n_unique_taxonomy_strings": int(cm.shape[0]),
    "otu_rows_dropped_no_k__": int((log.n_otu_rows - log.n_otu_rows_kept).sum()),
    "reads_dropped_no_k__": float((log.reads - log.reads_kept).sum()),
    "samples_with_no_kept_rows": int((log.n_otu_rows_kept == 0).sum()),
}
(out / "expert_input_summary.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))

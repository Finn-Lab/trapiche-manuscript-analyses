#!/usr/bin/env python3
"""Build the trapiche v1.1.3 re-run input for all public MGnify samples.

Takes the exact (study, sample) -> taxonomy files composition of the v1.1.2 run (selection in
DATA_SELECTION.md: pipeline v5.0 files, else v4.1/v4.0) and only:

- regenerates `sample_description_text` as description. name. alias (the order of the original analysis);
- drops all prediction outputs of the previous run;
- checks that every taxonomy file still exists.

Records keep their original order (sorted by study) and are split into chunks.

Usage:
    python TOOLS/AD_HOC/13_build_v1.1.3_rerun_input.py
"""
import json
import os
from pathlib import Path

import pandas as pd

SRC = "ANALYSIS/MGNIFY_ALL_SAMPLES/trapiche_v1.1.2_mgnify_all_results.ndjson"
SAMPLES_TSV = "DATA/MGNIFY_ALL_SAMPLES/samples.tsv"
OUT_DIR = Path("ANALYSIS/MGNIFY_ALL_SAMPLES/V1.1.3")
CHUNK_SIZE = 2000

OUTPUT_KEYS = {
    "community_vector",
    "text_predictions",
    "text_predictions_project",
    "text_predictions_sample",
    "raw_top_predictions",
    "raw_unambiguous_prediction",
    "constrained_top_predictions",
    "constrained_unambiguous_prediction",
    "final_selected_prediction",
    "final_selected_prediction_GOLD",
}


def unescape(v):
    return v.replace("\\n", "\n").replace("\\t", "\t").replace("\\\\", "\\") if isinstance(v, str) else v


def txt(*parts):
    return ". ".join(str(p).strip() for p in parts if isinstance(p, str) and p.strip()).strip().strip(". ")


samples = pd.read_csv(SAMPLES_TSV, sep="\t", low_memory=False).set_index("SAMPLE_ID")
for c in ["SAMPLE_DESC", "SAMPLE_NAME", "SAMPLE_ALIAS"]:
    samples[c] = samples[c].map(unescape)
sample_text = {
    sid: txt(r.SAMPLE_DESC, r.SAMPLE_NAME, r.SAMPLE_ALIAS) for sid, r in samples.iterrows()
}

(OUT_DIR / "chunks").mkdir(parents=True, exist_ok=True)
n = n_text_changed = n_missing_files = n_records_missing_files = 0
chunk_fh = None
with open(SRC) as src, open(OUT_DIR / "trapiche_input_all.ndjson", "w", encoding="utf-8") as full:
    for line in src:
        rec = {k: v for k, v in json.loads(line).items() if k not in OUTPUT_KEYS}
        new_text = sample_text[int(rec["sample_db_id"])]
        n_text_changed += new_text != rec["sample_description_text"]
        rec["sample_description_text"] = new_text

        missing = [p for p in rec["sample_taxonomy_paths"] if not os.path.exists(p)]
        n_missing_files += len(missing)
        n_records_missing_files += bool(missing)

        out = json.dumps(rec, ensure_ascii=False) + "\n"
        full.write(out)
        if n % CHUNK_SIZE == 0:
            if chunk_fh:
                chunk_fh.close()
            chunk_fh = open(OUT_DIR / "chunks" / f"chunk_{n // CHUNK_SIZE:03d}.ndjson", "w", encoding="utf-8")
        chunk_fh.write(out)
        n += 1
chunk_fh.close()

print(f"records: {n:,}  chunks: {(n - 1) // CHUNK_SIZE + 1}")
print(f"sample text changed: {n_text_changed:,}")
print(f"missing taxonomy files: {n_missing_files:,} in {n_records_missing_files:,} records")

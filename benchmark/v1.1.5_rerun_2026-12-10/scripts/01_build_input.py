#!/usr/bin/env python
"""Build the Trapiche v1.1.5 benchmark input from the original one.

Input : DATA/BENCHMARK/01.0_unseen_dataset_taxonomy_files.ndjson (6,050 samples; the input of
        the original benchmark run of 2025-11-07)
Output: benchmark/v1.1.5_rerun_2026-12-10/inputs/unseen_dataset_input_v1.1.5.ndjson

Records, order and fields are kept as they are. Taxonomy file paths are relative to the repo root
(DATA/BENCHMARK/TAXONOMY_FILES/...); every referenced file must exist.
Usage (repo root): python benchmark/v1.1.5_rerun_2026-12-10/scripts/01_build_input.py
"""
import json, sys
from pathlib import Path

src = Path("DATA/BENCHMARK/01.0_unseen_dataset_taxonomy_files.ndjson")
dst = Path("benchmark/v1.1.5_rerun_2026-12-10/inputs/unseen_dataset_input_v1.1.5.ndjson")

n = n_files = 0
missing = []
with src.open() as fin, dst.open("w") as fout:
    for line in fin:
        r = json.loads(line)
        missing += [p for p in r["taxonomy_files_paths"] if not Path(p).is_file()]
        n += 1; n_files += len(r["taxonomy_files_paths"])
        fout.write(json.dumps(r) + "\n")
print(f"records {n}, taxonomy files {n_files}, missing {len(missing)}")
if missing:
    sys.exit("missing files, e.g. " + "; ".join(missing[:3]))

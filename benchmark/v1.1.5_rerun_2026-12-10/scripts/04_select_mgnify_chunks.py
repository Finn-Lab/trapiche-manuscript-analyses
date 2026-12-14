#!/usr/bin/env python
"""Choose the MGnify v1.1.3 chunks to rerun with v1.1.5: every chunk that holds one of the 267
curated samples (used_for_f1 = yes), plus one other chunk drawn at random (seed 20261210).
Whole chunks are rerun because the sample-over-study text heuristic works within the input.
Usage: python 04_select_mgnify_chunks.py <V1.1.3 dir with chunks/> <manual_curation_confident_281_samples.tsv> <out list>
"""
import csv, glob, json, random, sys
from pathlib import Path

v113, cur_tsv, out = sys.argv[1:]
ids = {r["sample_accession"] for r in csv.DictReader(open(cur_tsv), delimiter="\t") if r["used_for_f1"] == "yes"}
chunks = sorted(glob.glob(f"{v113}/chunks/chunk_*.ndjson"))
hit = [c for c in chunks if any({(r := json.loads(l))["sample_primary_accession"], r["sample_id"]} & ids for l in open(c))]
rest = [c for c in chunks if c not in hit]
extra = random.Random(20261210).choice(rest)
sel = hit + [extra]
Path(out).write_text("\n".join(Path(c).stem for c in sel) + "\n")
print(f"{len(ids)} curated samples in {len(hit)} chunks; random extra chunk {Path(extra).stem}; total {len(sel)}")

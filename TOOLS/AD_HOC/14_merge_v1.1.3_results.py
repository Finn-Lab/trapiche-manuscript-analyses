#!/usr/bin/env python3
"""Merge the trapiche v1.1.3 chunk outputs into one file, with integrity checks.

Checks, per chunk, that the output has one record per input record in the same
order ((study_id, sample_db_id) match line by line), and globally that there are
no duplicate pairs. Aborts without writing the merged file if any check fails.

Usage:
    python TOOLS/AD_HOC/14_merge_v1.1.3_results.py
"""
import json
import sys
from pathlib import Path

D = Path("ANALYSIS/MGNIFY_ALL_SAMPLES/V1.1.3")
OUT = Path("ANALYSIS/MGNIFY_ALL_SAMPLES/trapiche_v1.1.3_mgnify_all_results.ndjson")


def key(rec):
    return str(rec["study_id"]), str(rec["sample_db_id"])


chunks = sorted((D / "chunks").glob("chunk_*.ndjson"))
problems = []
seen = set()
n = n_with_prediction = 0
tmp = OUT.with_suffix(".ndjson.partial")
with open(tmp, "w", encoding="utf-8") as out:
    for chunk in chunks:
        res = D / "outputs" / chunk.name.replace(".ndjson", ".trapiche_results.ndjson")
        if not res.exists():
            problems.append(f"missing output for {chunk.name}")
            continue
        with open(chunk) as fi, open(res) as fo:
            in_lines, out_lines = fi.readlines(), fo.readlines()
        if len(in_lines) != len(out_lines):
            problems.append(f"{chunk.name}: {len(in_lines)} inputs vs {len(out_lines)} outputs")
            continue
        for li, lo in zip(in_lines, out_lines):
            rin, rout = json.loads(li), json.loads(lo)
            if key(rin) != key(rout):
                problems.append(f"{chunk.name}: order mismatch {key(rin)} vs {key(rout)}")
                break
            if key(rout) in seen:
                problems.append(f"duplicate pair {key(rout)}")
            seen.add(key(rout))
            n_with_prediction += bool(rout.get("final_selected_prediction"))
            out.write(lo)
            n += 1

if problems:
    tmp.unlink()
    print(f"{len(problems)} problem(s); merged file NOT written:", *problems[:20], sep="\n  ")
    sys.exit(1)
tmp.rename(OUT)
print(f"wrote {OUT}: {n:,} records from {len(chunks)} chunks, {len(seen):,} unique pairs, "
      f"{n_with_prediction:,} with final_selected_prediction")

#!/usr/bin/env python
"""Scalability: run time per workflow step from Trapiche log timestamps.

Sources (Trapiche run logs, not tracked in git):
  DATA/COMPUTE_BENCHMARK/TRAPICHE_SCALING{,_2}/trapiche.scaling.nNNNNN.log  (2025-11-19, pre-v1.0.4 code, same model
  snapshots as v1.1.5). Series 1 input held only 6,050 samples (runs >= n06316 used all 6,050); series 2 went to 10,000.
  SLURM accounting for these jobs is no longer kept, so cores and memory are unknown.
Memory comes from the v1.1.5 MGnify chunk jobs (array 50906166; see ../v1.1.5_rerun_2026-12-10).
Usage: python 04_scaling_from_logs.py <folder containing DATA/COMPUTE_BENCHMARK> <out tsv>
"""
import datetime as dt, glob, re, sys
import pandas as pd
root, out = sys.argv[1], sys.argv[2]
ts = lambda s: dt.datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S")  # noqa: E731
rows = []
for series in ["TRAPICHE_SCALING", "TRAPICHE_SCALING_2"]:
    for f in sorted(glob.glob(f"{root}/DATA/COMPUTE_BENCHMARK/{series}/*.log")):
        L = [l for l in open(f) if re.match(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d,", l)]
        g = lambda k: next((ts(l) for l in L if k in l), None)  # noqa: E731
        t0, tv, tt, te = g("CLI invoked"), g("Running Taxonomy Vectorization"), g("Running TaxonomyToBiome step"), g("Workflow finished")
        n = next((int(m.group(1)) for l in L for m in [re.search(r"n_samples=(\d+)", l)] if m), None)
        if None in (t0, tv, tt, te, n):
            continue
        rows.append(dict(series=series[-1] if series.endswith("2") else "1", requested=int(re.search(r"n(\d+)\.log", f).group(1)),
                         n_samples=n, text_s=(tv - t0).seconds, vectorise_s=(tt - tv).seconds,
                         taxonomy_s=(te - tt).seconds, total_s=(te - t0).seconds))
df = pd.DataFrame(rows).copy()
df.to_csv(out, sep="\t", index=False)
for s, d in df.groupby("series"):
    d = d.drop_duplicates("n_samples")
    big = d[d.n_samples >= 1000]
    slope = ((big.total_s - big.total_s.mean()) * (big.n_samples - big.n_samples.mean())).sum() / ((big.n_samples - big.n_samples.mean()) ** 2).sum()
    print(f"series {s}: {len(d)} sizes, slope {slope:.3f} s/sample, intercept {big.total_s.mean() - slope * big.n_samples.mean():.0f} s")
print(df.to_string(index=False))

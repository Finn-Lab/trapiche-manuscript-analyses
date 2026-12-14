#!/usr/bin/env python
"""Supplementary Table 1 with an EXPERT column.

Parsing is the notebook's (cell 82, parse_time/parse_gb/parse_log_file; jobinfo
blocks at the end of each SLURM log), extended with "Mem reserved". Aggregation
follows the brief: wall time and memory x wall time summed over jobs; peak and
reserved memory = maximum over jobs; memory x wall time from each job's peak
memory; GiB = 2^30 bytes (jobinfo's G/M/K suffixes are binary); throughput =
samples / total wall time.

Logs:
  ONN4MST  : <archive>/DATA/COMPUTE_BENCHMARK/ONN4MST/*.log (27 jobs)
  Trapiche : <archive>/DATA/COMPUTE_BENCHMARK/TRAPICHE/trapiche.unseen_ds.log (1 job)
  EXPERT   : <run>/logs/expert_{build,convert,search}.*.log (3 jobs)
Writes compute_resources.csv and compute_resources_per_job.csv to four_methods/.
"""
import argparse
import re
from pathlib import Path

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--archive", required=True, help="folder containing DATA/COMPUTE_BENCHMARK (job logs, not tracked in git)")
ap.add_argument("--expert-logs", required=True)
ap.add_argument("--n-samples", type=int, default=6050)
ap.add_argument("--out", default="benchmark/expert_bootstrap_2026-12-08/four_methods")
a = ap.parse_args()


def parse_time(timestr):  # notebook cell 82
    if not timestr or timestr.strip() == "--":
        return 0.0
    timestr = timestr.strip()
    if '-' in timestr:
        days, hms = timestr.split('-')
        h, m, s = map(int, hms.split(':'))
        return int(days) * 24 + h + m / 60 + s / 3600
    h, m, s = map(int, timestr.split(':'))
    return h + m / 60 + s / 3600


def parse_gb(mem_str):  # notebook cell 82 (G = GiB)
    mem_str = mem_str.strip().split()[0]
    if mem_str.endswith('G'):
        return float(mem_str[:-1])
    if mem_str.endswith('M'):
        return float(mem_str[:-1]) / 1024
    if mem_str.endswith('K'):
        return float(mem_str[:-1]) / (1024 ** 2)
    return float(mem_str)


def parse_log_file(path):  # notebook cell 82 + reserved memory, node, cores
    text = Path(path).read_text(errors="ignore")

    def find(pattern):
        m = re.search(pattern, text)  # first match, as in the notebook
        return m.group(1).strip() if m else None
    r = {"file": str(path)}
    r["walltime_h"] = parse_time(find(r"Used walltime\s*:\s*([0-9\-: ]+)"))
    r["mem_reserved_gib"] = parse_gb(find(r"Mem reserved\s*:\s*([0-9\.]+[GMK])"))
    r["mem_peak_gib"] = parse_gb(find(r"Max Mem used\s*:\s*([0-9\.]+[GMK])"))
    r["mem_wall_gib_h"] = r["mem_peak_gib"] * r["walltime_h"]
    r["node"] = find(r"Nodes\s*:\s*(\S+)")
    r["cores"] = find(r"Cores\s*:\s*(\S+)")
    return r


groups = {
    "ONN4MST": sorted((Path(a.archive) / "DATA/COMPUTE_BENCHMARK/ONN4MST").glob("*.log")),
    "Trapiche": [Path(a.archive) / "DATA/COMPUTE_BENCHMARK/TRAPICHE/trapiche.unseen_ds.log"],
    "EXPERT": sorted(Path(a.expert_logs).glob("expert_*.log")),
    "EXPERT (convert + search only)": sorted(Path(a.expert_logs).glob("expert_[cs]*.log")),
}
per_job, rows = [], []
for name, logs in groups.items():
    df = pd.DataFrame([parse_log_file(p) for p in logs]).assign(method=name)
    per_job.append(df)
    tot_h = df.walltime_h.sum()
    rows.append({
        "method": name, "slurm_jobs": len(df), "total_wall_time_h": tot_h,
        "peak_memory_gib": df.mem_peak_gib.max(), "reserved_memory_gib": df.mem_reserved_gib.max(),
        "memory_x_wall_time_gib_h": df.mem_wall_gib_h.sum(),
        "throughput_samples_per_h": a.n_samples / tot_h if tot_h else float("nan"),
        "n_samples": a.n_samples, "nodes": ";".join(sorted(set(df.node.dropna()))),
        "cores_per_job": ";".join(sorted(set(df.cores.dropna())))})
out = Path(a.out)
pd.DataFrame(rows).to_csv(out / "compute_resources.csv", index=False, float_format="%.4f")
pd.concat(per_job).to_csv(out / "compute_resources_per_job.csv", index=False, float_format="%.5f")
print(pd.DataFrame(rows).drop(columns=["nodes"]).to_string(index=False))

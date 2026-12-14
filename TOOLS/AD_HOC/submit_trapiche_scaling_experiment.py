#!/usr/bin/env python3
"""
submit_trapiche_scaling_experiment.py

Submit 20 trapiche jobs to SLURM to study scaling of memory usage and wall time.

- Sample counts: from 1 up to 10,000 (20 jobs, monotonically increasing).
- Memory requests: from 40G up to 190G (linearly spaced).
- Assumes:
    - `trapiche` is on $PATH.
    - `sacct` is available to query SLURM job usage.
    - The metadata file is NDJSON with one sample per line.
    - trapiche can read samples from STDIN when no input path is given.

Run:
    python submit_trapiche_scaling_experiment.py --dry-run
    python submit_trapiche_scaling_experiment.py --submit
"""

import os
import math
import argparse
import subprocess
from pathlib import Path
import time


# --- paths -------------------------------------------------------------------

# Input metadata NDJSON (one sample per line)
SAMPLES_METADATA_NDJSON = "DATA/CURATED_DATASET/shallow_projects_ds_metadata_trapiche_ready.ndjson"

# Base directory for logs
BASE_LOG_DIR = "DATA/COMPUTE_BENCHMARK/TRAPICHE_SCALING_2"

# Base directory for trapiche outputs
BASE_OUTPUT_DIR = "DATA/BENCHMARK/TRAPICHE_SCALING_2"

# Number of jobs, min/max samples, min/max memory
N_JOBS = 20
MIN_SAMPLES = 1
MAX_SAMPLES = 10_000
MIN_MEM_GB = 1
MAX_MEM_GB = 190

# SLURM options
TIME_LIMIT = "2-00"  # 2 days
PARTITION = None     # partition name, or None to omit
ACCOUNT = None       # account name, or None to omit

STAGGER_SECONDS = 4 * 60  # wait time between job submissions


# -----------------------------------------------------------------------------


def make_monotonic_sample_counts(n_jobs, min_n, max_n):
    """
    Create n_jobs monotonically increasing integer sample counts between
    min_n and max_n inclusive, with roughly linear spacing.
    """
    if n_jobs < 2:
        return [max(min_n, max_n)]

    step = (max_n - min_n) / (n_jobs - 1)

    counts = []
    for i in range(n_jobs):
        raw = min_n + i * step
        v = int(round(raw))
        if counts and v <= counts[-1]:
            v = counts[-1] + 1
        if v > max_n:
            v = max_n
        counts.append(v)

    # Force boundaries exactly and ensure monotonicity again
    counts[0] = min_n
    counts[-1] = max_n
    for i in range(1, len(counts)):
        if counts[i] <= counts[i - 1]:
            counts[i] = min(max_n, counts[i - 1] + 1)

    return counts


def make_memory_requests(n_jobs, min_mem_gb, max_mem_gb, base_mem_gb=40):
    """
    Create n_jobs integer memory requests in GB between min_mem_gb and max_mem_gb
    inclusive with linear spacing.
    """
    if n_jobs < 2:
        return [max(min_mem_gb, max_mem_gb)]

    step = (max_mem_gb - min_mem_gb) / (n_jobs - 1)
    mems = []
    for i in range(n_jobs):
        raw = min_mem_gb + i * step
        v = int(round(raw))
        mems.append(v)

    mems[0] = min_mem_gb
    mems[-1] = max_mem_gb
    mems = [max(base_mem_gb, v) for v in mems]
    return mems


def build_sbatch_command(n_samples, mem_gb, dry_run=False):
    """
    Build the sbatch command (list of args) for a single job.
    """
    # Ensure directories exist
    Path(BASE_LOG_DIR).mkdir(parents=True, exist_ok=True)
    Path(BASE_OUTPUT_DIR).mkdir(parents=True, exist_ok=True)

    job_tag = f"n{n_samples:05d}"
    log_file = os.path.join(BASE_LOG_DIR, f"trapiche.scaling.{job_tag}.log")
    output_file = os.path.join(BASE_OUTPUT_DIR, f"trapiche.scaling.{job_tag}.ndjson")

    # We pipe the first n_samples lines to trapiche via STDIN.
    # Assuming trapiche reads from STDIN when no input file argument is given.
    wrap_cmd = f"""
    grep -Fv 'my_files_paths": []' {SAMPLES_METADATA_NDJSON} \\
    | shuf  \\
    | head -n {n_samples} \\
    | trapiche -o {output_file} --log-file {log_file} --disable-minimal-result --sample-study-text-heuristic; \\
    sacct -j \$SLURM_JOB_ID -o JobID,Elapsed,MaxRSS,ReqMem,AllocCPUS >> {log_file}
"""

    sbatch_cmd = [
        "sbatch",
        f"--time={TIME_LIMIT}",
        f"--mem={mem_gb}G",
        f"--output={log_file}",
    ]

    if PARTITION:
        sbatch_cmd.append(f"--partition={PARTITION}")
    if ACCOUNT:
        sbatch_cmd.append(f"--account={ACCOUNT}")

    sbatch_cmd.extend([f'--wrap="{wrap_cmd}"'])

    if dry_run:
        print("#" * 80)
        print("# SBATCH command for", job_tag)
        print(" ".join(sbatch_cmd))
        print("#" * 80)

    return sbatch_cmd


def main():
    parser = argparse.ArgumentParser(
        description="Submit trapiche scaling experiment jobs to SLURM."
    )
    parser.add_argument(
        "--submit",
        action="store_true",
        help="Actually run sbatch commands (otherwise dry-run print only).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print sbatch commands instead of running them.",
    )
    args = parser.parse_args()

    dry_run = args.dry_run or not args.submit

    sample_counts = make_monotonic_sample_counts(N_JOBS, MIN_SAMPLES, MAX_SAMPLES)
    mem_requests = make_memory_requests(N_JOBS, MIN_MEM_GB, MAX_MEM_GB)

    if len(sample_counts) != N_JOBS or len(mem_requests) != N_JOBS:
        raise RuntimeError("Internal error: incorrect number of jobs produced")

    print("Planned jobs:")
    for i, (n_samp, mem) in enumerate(zip(sample_counts, mem_requests), start=1):
        print(f"  Job {i:02d}: samples = {n_samp:5d}, mem = {mem:3d}G")

    for n_samp, mem in zip(sample_counts, mem_requests):
        cmd = build_sbatch_command(n_samp, mem, dry_run=dry_run)
        if not dry_run:
            subprocess.run(cmd, check=True)
            time.sleep(STAGGER_SECONDS)


if __name__ == "__main__":
    main()

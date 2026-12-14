#!/bin/bash
#SBATCH --job-name=trapiche_bootstrap
#SBATCH --time=02:00:00
#SBATCH --mem=8G
#SBATCH --cpus-per-task=1
#SBATCH --output=benchmark/expert_bootstrap_2026-12-08/logs/bootstrap_%j.log
# Submit from the repository root:
#   [BENCH_ANALYSIS=four_methods EXPERT_KEY=expert_0.5] PY=/path/to/bootstrap_venv/bin/python sbatch benchmark/expert_bootstrap_2026-12-08/scripts/run_bootstrap.sbatch
set -euo pipefail
: "${PY:?set PY to the python of the bootstrap environment}"
S=benchmark/expert_bootstrap_2026-12-08/scripts
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
echo "analysis=${BENCH_ANALYSIS:-original} expert_key=${EXPERT_KEY:-}"
echo "job $SLURM_JOB_ID on $(hostname) $(date -Is); git $(git rev-parse HEAD)"
$PY $S/01_point_estimates.py
$PY $S/02_bootstrap.py --reps 1000 --seed 20261208
$PY $S/03_hashseed_sensitivity.py --n-seeds 100
echo "finished $(date -Is)"
sacct -j "$SLURM_JOB_ID" -o JobID,Elapsed,MaxRSS,ReqMem,AllocCPUS || true

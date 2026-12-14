#!/bin/bash
#SBATCH --job-name=trapiche_fig_expert
#SBATCH --time=00:30:00
#SBATCH --mem=8G
#SBATCH --cpus-per-task=1
#SBATCH --output=benchmark/expert_bootstrap_2026-12-08/logs/figures_expert_%j.log
# Manuscript figures with EXPERT as the comparator (four-method evaluation set).
# Submit from the repo root after run_bootstrap.sbatch with BENCH_ANALYSIS=four_methods:
#   PY=/path/to/bootstrap_venv/bin/python sbatch benchmark/expert_bootstrap_2026-12-08/scripts/run_figures_expert.sbatch
set -euo pipefail
: "${PY:?set PY to the python of the bootstrap environment}"
S=benchmark/expert_bootstrap_2026-12-08/scripts
export PYTHONHASHSEED=0 BENCH_ANALYSIS=four_methods EXPERT_KEY=expert_0.5 FIG_SUBDIR=figures_manuscript
echo "job $SLURM_JOB_ID on $(hostname) $(date -Is); git $(git rev-parse HEAD)"
FIG_METHODS=expert_0.5,trapiche_taxo,trapiche_full $PY $S/04_figures.py
WITH_TRAPICHE=1 $PY $S/expert/06_confusion_matrices.py
echo "finished $(date -Is)"
sacct -j "$SLURM_JOB_ID" -o JobID,Elapsed,MaxRSS,ReqMem,AllocCPUS || true

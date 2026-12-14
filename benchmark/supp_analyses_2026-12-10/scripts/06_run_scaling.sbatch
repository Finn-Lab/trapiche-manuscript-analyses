#!/bin/bash
#SBATCH --job-name=trapiche_v115_scaling
#SBATCH --time=06:00:00
#SBATCH --mem=76G
#SBATCH --cpus-per-task=1
#SBATCH --array=0-7
#SBATCH --output=benchmark/supp_analyses_2026-12-10/logs/scaling_%A_%a.log
# Trapiche v1.1.5 scaling series: one job per input size, same settings and node type as the benchmark
# run (../../v1.1.5_rerun_2026-12-10/scripts/02_run_trapiche_v1.1.5.sbatch). Submit from the repo root:
#   TRAPICHE_ENV=/path/to/env_trapiche_v1.1.5_cpu HF_HOME=/path/to/hf_home sbatch --export=ALL <this file>
set -uo pipefail
: "${TRAPICHE_ENV:?}"; : "${HF_HOME:?}"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export OMP_NUM_THREADS=1 TF_NUM_INTRAOP_THREADS=1 TF_NUM_INTEROP_THREADS=1 TF_CPP_MIN_LOG_LEVEL=2
S=benchmark/supp_analyses_2026-12-10/scaling
IN=$(ls $S/inputs/scaling_n*.ndjson | sort | sed -n "$((SLURM_ARRAY_TASK_ID+1))p")
N=$(basename $IN .ndjson)
OUT=$S/outputs/${N}_v1.1.5.ndjson
echo "job ${SLURM_JOB_ID} on $(hostname) $(date -Is); input $IN n=$(wc -l < $IN)"
lscpu | grep -E "Model name"
/usr/bin/time -v $TRAPICHE_ENV/bin/trapiche "$IN" -o "$OUT" --log-file benchmark/supp_analyses_2026-12-10/logs/${N}.trapiche.log \
    --disable-minimal-result --sample-study-text-heuristic
RC=$?
echo "trapiche exit=$RC output_lines=$(wc -l < $OUT 2>/dev/null || echo 0) $(date -Is)"
exit $RC

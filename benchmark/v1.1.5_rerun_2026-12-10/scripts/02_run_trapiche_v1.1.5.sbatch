#!/bin/bash
#SBATCH --job-name=trapiche_v115_bench
#SBATCH --time=06:00:00
#SBATCH --mem=76G
#SBATCH --cpus-per-task=1
#SBATCH --output=benchmark/v1.1.5_rerun_2026-12-10/logs/trapiche_v1.1.5_benchmark_%j.log
# Trapiche v1.1.5 on the 6,050 benchmark samples, with the flags of the original benchmark run
# (2025-11-07: --disable-minimal-result --sample-study-text-heuristic, 1 core, 76 GB) and the
# built-in text classifier (no external text labels in the input). Same node type as the EXPERT
# jobs, so this job also gives the Trapiche compute figures. Submit from the repo root:
#   TRAPICHE_ENV=/path/to/env_trapiche_v1.1.5_cpu HF_HOME=/path/to/hf_home sbatch --export=ALL <this file>
set -uo pipefail
: "${TRAPICHE_ENV:?}"; : "${HF_HOME:?}"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export OMP_NUM_THREADS=1 TF_NUM_INTRAOP_THREADS=1 TF_NUM_INTEROP_THREADS=1 TF_CPP_MIN_LOG_LEVEL=2
B=benchmark/v1.1.5_rerun_2026-12-10
IN=$B/inputs/unseen_dataset_input_v1.1.5.ndjson
OUT=$B/outputs/unseen_dataset_trapiche_v1.1.5.ndjson
echo "job ${SLURM_JOB_ID} on $(hostname) $(date -Is); repo git $(git rev-parse HEAD)"
lscpu | grep -E "Model name|^CPU\(s\)|Socket"
$TRAPICHE_ENV/bin/python -c "import trapiche, torch, tensorflow, transformers; print('trapiche', trapiche.__version__, 'torch', torch.__version__, 'tensorflow', tensorflow.__version__, 'transformers', transformers.__version__)" 2>/dev/null
ls $HF_HOME/hub/*/snapshots
echo "input $IN n=$(wc -l < $IN)"
/usr/bin/time -v $TRAPICHE_ENV/bin/trapiche "$IN" -o "$OUT" --log-file $B/logs/trapiche_v1.1.5_benchmark_${SLURM_JOB_ID}.trapiche.log \
    --disable-minimal-result --sample-study-text-heuristic
RC=$?
echo "trapiche exit=$RC output_lines=$(wc -l < $OUT 2>/dev/null || echo 0) $(date -Is)"
sha256sum $OUT
sacct -j "$SLURM_JOB_ID" -o JobID,Elapsed,MaxRSS,ReqMem,AllocCPUS || true
exit $RC

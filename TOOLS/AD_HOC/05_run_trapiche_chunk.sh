#!/bin/bash
# Usage: 05_run_trapiche_chunk.sh <input.ndjson> <output.ndjson>
# Runs trapiche on one chunk, keeping text, vectorise and taxonomy results, and appends SLURM usage to
# the log. TRAPICHE_VENV: virtualenv with trapiche installed (models in the Hugging Face cache).
set -uo pipefail
: "${TRAPICHE_VENV:?set TRAPICHE_VENV to a virtualenv with trapiche installed}"
IN=$1; OUT=$2
LOG=${OUT%.ndjson}.trapiche.log
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export TRAPICHE_KEEP_TEXT_RESULTS=true TRAPICHE_KEEP_VECTORISE_RESULTS=true TRAPICHE_KEEP_TAXONOMY_RESULTS=true
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-4} TF_CPP_MIN_LOG_LEVEL=2
source "$TRAPICHE_VENV/bin/activate"
echo "[$(date)] start trapiche=$(python -c "import trapiche; print(trapiche.__version__)") job=${SLURM_JOB_ID:-} input=$IN n=$(wc -l < $IN) cpus=${SLURM_CPUS_PER_TASK:-}"
/usr/bin/time -v trapiche "$IN" -o "$OUT" --log-file "$LOG" --disable-minimal-result --sample-study-text-heuristic
RC=$?
echo "[$(date)] trapiche exit=$RC output_lines=$(wc -l < $OUT 2>/dev/null || echo 0)"
[ -n "${SLURM_JOB_ID:-}" ] && sacct -j "$SLURM_JOB_ID" -o JobID,Elapsed,MaxRSS,ReqMem,AllocCPUS
exit $RC

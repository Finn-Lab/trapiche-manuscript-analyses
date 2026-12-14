#!/bin/bash
#SBATCH --job-name=trapiche_v115_mgnify
#SBATCH --array=0-42%43
#SBATCH --time=02:00:00
#SBATCH --mem=45G
#SBATCH --cpus-per-task=4
#SBATCH --output=benchmark/v1.1.5_rerun_2026-12-10/logs/mgnify_subset/chunk_%a_%A.slurm.out
# Trapiche v1.1.5 on the MGnify v1.1.3 input chunks listed in inputs/mgnify_subset_chunks.txt,
# with the settings of the v1.1.3 run (TOOLS/AD_HOC/05_run_trapiche_chunk.sh: keep text,
# vectorise and taxonomy results; --disable-minimal-result --sample-study-text-heuristic; 4 cores).
# Submit from the repo root:
#   TRAPICHE_ENV=... HF_HOME=... V113=<dir with chunks/> OUTDIR=<dir> sbatch --export=ALL <this file>
set -uo pipefail
: "${TRAPICHE_ENV:?}"; : "${HF_HOME:?}"; : "${V113:?}"; : "${OUTDIR:?}"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export TRAPICHE_KEEP_TEXT_RESULTS=true TRAPICHE_KEEP_VECTORISE_RESULTS=true TRAPICHE_KEEP_TAXONOMY_RESULTS=true
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-4} TF_CPP_MIN_LOG_LEVEL=2
C=$(sed -n "$((SLURM_ARRAY_TASK_ID + 1))p" benchmark/v1.1.5_rerun_2026-12-10/inputs/mgnify_subset_chunks.txt)
IN=$V113/chunks/$C.ndjson
OUT=$OUTDIR/$C.trapiche_results_v1.1.5.ndjson
mkdir -p $OUTDIR
echo "[$(date -Is)] $C job=${SLURM_JOB_ID} host=$(hostname) n=$(wc -l < $IN) trapiche=$($TRAPICHE_ENV/bin/python -c 'import trapiche; print(trapiche.__version__)' 2>/dev/null)"
/usr/bin/time -v $TRAPICHE_ENV/bin/trapiche "$IN" -o "$OUT" --log-file ${OUT%.ndjson}.trapiche.log \
    --disable-minimal-result --sample-study-text-heuristic
RC=$?
echo "[$(date -Is)] exit=$RC output_lines=$(wc -l < $OUT 2>/dev/null || echo 0)"
sacct -j "$SLURM_JOB_ID" -o JobID,Elapsed,MaxRSS,ReqMem,AllocCPUS || true
exit $RC

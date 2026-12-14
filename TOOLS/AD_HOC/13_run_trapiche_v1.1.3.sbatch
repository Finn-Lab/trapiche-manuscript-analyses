#!/bin/bash
#SBATCH --job-name=trapiche_v113_all
#SBATCH --array=0-186%40
#SBATCH --time=01:00:00
#SBATCH --mem=45G
#SBATCH --cpus-per-task=4
#SBATCH --output=ANALYSIS/MGNIFY_ALL_SAMPLES/V1.1.3/logs/chunk_%3a.slurm.out
# trapiche v1.1.3 (CPU), full non-minimal output, on the 372,124 public MGnify (study, sample) pairs
# (input: TOOLS/AD_HOC/13_build_v1.1.3_rerun_input.py). Set --array to the number of chunks.
# Submit from the repo root: TRAPICHE_VENV=<trapiche v1.1.3 virtualenv> sbatch --export=ALL <this file>
ID=$(printf "%03d" $SLURM_ARRAY_TASK_ID)
IN=ANALYSIS/MGNIFY_ALL_SAMPLES/V1.1.3/chunks/chunk_${ID}.ndjson
OUT=ANALYSIS/MGNIFY_ALL_SAMPLES/V1.1.3/outputs/chunk_${ID}.trapiche_results.ndjson
mkdir -p ANALYSIS/MGNIFY_ALL_SAMPLES/V1.1.3/outputs
if [ -s "$OUT" ] && [ "$(wc -l < $OUT)" -eq "$(wc -l < $IN)" ]; then echo "already done: $OUT"; exit 0; fi
TOOLS/AD_HOC/05_run_trapiche_chunk.sh "$IN" "$OUT"

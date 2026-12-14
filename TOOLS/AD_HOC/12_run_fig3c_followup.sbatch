#!/bin/bash
#SBATCH --job-name=fig3c_followup
#SBATCH --array=0-2
#SBATCH --time=01:00:00
#SBATCH --mem=45G
#SBATCH --cpus-per-task=4
#SBATCH --output=ANALYSIS/FIG3C_VERSION_COMPARISON/logs/%x_%a.slurm.out
# Follow-up runs: v1.1.2 with Candidatus parsing patched (inputs A, B) and plain v1.1.2 on input D.
set -uo pipefail
# Submit from the repo root with ENVS set: sbatch --export=ALL <this file>
: "${ENVS:?directory with the trapiche_v1.0.4_cpu and trapiche_v1.1.2_cpu virtualenvs}"
D=ANALYSIS/FIG3C_VERSION_COMPARISON
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-4} TF_CPP_MIN_LOG_LEVEL=2
source $ENVS/trapiche_v1.1.2_cpu/bin/activate
case $SLURM_ARRAY_TASK_ID in
  0) V=v1.1.2-candidatus-patched; I=A_old_text_old_files; RUN="python TOOLS/AD_HOC/12_trapiche_v1.1.2_candidatus_patched.py" ;;
  1) V=v1.1.2-candidatus-patched; I=B_new_text_new_files; RUN="python TOOLS/AD_HOC/12_trapiche_v1.1.2_candidatus_patched.py" ;;
  2) V=v1.1.2; I=D_new_proj_text_old_samp_text_new_files; RUN="python -m trapiche.cli" ;;
esac
OUT=$D/outputs/trapiche_${V}__${I}.ndjson
$RUN $D/inputs/$I.ndjson -o $OUT --log-file ${OUT%.ndjson}.log --disable-minimal-result --sample-study-text-heuristic
echo "exit=$? output_lines=$(wc -l < $OUT)"

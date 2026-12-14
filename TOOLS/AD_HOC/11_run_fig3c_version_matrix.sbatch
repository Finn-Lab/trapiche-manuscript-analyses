#!/bin/bash
#SBATCH --job-name=fig3c_version_matrix
#SBATCH --array=0-8
#SBATCH --time=02:00:00
#SBATCH --mem=45G
#SBATCH --cpus-per-task=4
#SBATCH --output=ANALYSIS/FIG3C_VERSION_COMPARISON/logs/%x_%a.slurm.out
# Fig 3c version comparison: trapiche {v1.0.3, v1.0.4, v1.1.2} x inputs {A, B, C}
# (see TOOLS/AD_HOC/11_build_fig3c_version_inputs.py). v1.0.3 runs from its source tree in the v1.0.4 venv
# (the two differ only in trapiche/taxonomy_prediction.py; same dependencies).
set -uo pipefail
# Submit from the repo root with ENVS and SRC_V103 set: sbatch --export=ALL <this file>
: "${ENVS:?directory with the trapiche_v1.0.4_cpu and trapiche_v1.1.2_cpu virtualenvs}"
: "${SRC_V103:?trapiche v1.0.3 source tree (git tag v1.0.3)}"
D=ANALYSIS/FIG3C_VERSION_COMPARISON
VERSIONS=(v1.0.3 v1.0.4 v1.1.2)
INPUTS=(A_old_text_old_files B_new_text_new_files C_old_text_new_files)
V=${VERSIONS[$((SLURM_ARRAY_TASK_ID / 3))]}
I=${INPUTS[$((SLURM_ARRAY_TASK_ID % 3))]}
IN=$D/inputs/$I.ndjson
OUT=$D/outputs/trapiche_${V}__${I}.ndjson
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export TRAPICHE_KEEP_TEXT_RESULTS=true TRAPICHE_KEEP_VECTORISE_RESULTS=true TRAPICHE_KEEP_TAXONOMY_RESULTS=true
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-4} TF_CPP_MIN_LOG_LEVEL=2
case $V in
  v1.0.3) source $ENVS/trapiche_v1.0.4_cpu/bin/activate; export PYTHONPATH=$SRC_V103 ;;
  v1.0.4) source $ENVS/trapiche_v1.0.4_cpu/bin/activate ;;
  v1.1.2) source $ENVS/trapiche_v1.1.2_cpu/bin/activate ;;
esac
echo "[$(date)] $V $I n=$(wc -l < $IN)"
python -c "import trapiche; print('trapiche module', trapiche.__file__, trapiche.__version__)"
python -m trapiche.cli "$IN" -o "$OUT" --log-file "${OUT%.ndjson}.log" --disable-minimal-result --sample-study-text-heuristic
RC=$?
echo "[$(date)] exit=$RC output_lines=$(wc -l < $OUT 2>/dev/null || echo 0)"
exit $RC

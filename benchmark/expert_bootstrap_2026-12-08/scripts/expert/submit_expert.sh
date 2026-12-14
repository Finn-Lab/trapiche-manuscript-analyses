#!/bin/bash
# Submit the EXPERT run as three chained SLURM jobs on dual AMD EPYC 9555 nodes,
# 1 core each as in the original benchmark jobs.
# Each job appends its SLURM accounting to its log (Supplementary Table 1).
#
# Run from the repository root. Required environment variables:
#   PY        python with pandas (e.g. bootstrap_venv/bin/python)
#   MM        micromamba binary;  MAMBA_ROOT_PREFIX set;  env name expert_v0.2
#   TAXROOT   directory containing DATA/BENCHMARK/TAXONOMY_FILES
#   RUN       output directory for this run
#   DB        ete3 sqlite built from the NCBI taxdump of 2020-11-01
#   MODEL     extracted general_model directory (EXPERT v0.2-m release)
set -euo pipefail
: "${PY:?}" "${MM:?}" "${MAMBA_ROOT_PREFIX:?}" "${TAXROOT:?}" "${RUN:?}" "${DB:?}" "${MODEL:?}"
S=$(dirname "$0")
mkdir -p "$RUN/logs"
X="expert_v0.2"
COMMON=(--cpus-per-task=1 --time=04:00:00 --parsable)

j1=$(sbatch "${COMMON[@]}" --mem=16G --job-name=expert_build --output="$RUN/logs/expert_build.%j.log" \
  --wrap="set -e; $PY $S/01_build_expert_countmatrix.py --taxonomy-root $TAXROOT --out $RUN; \
          echo $RUN/expert_countmatrix.tsv > $RUN/inputList; sacct -j \$SLURM_JOB_ID -o JobID,Elapsed,MaxRSS,ReqMem,AllocCPUS")
j2=$(sbatch "${COMMON[@]}" --mem=32G --job-name=expert_convert --dependency=afterok:$j1 \
  --output="$RUN/logs/expert_convert.%j.log" \
  --wrap="set -e; cd $RUN; $MM run -n $X expert convert -i $RUN/inputList -o $RUN/expert_input.h5 --in-cm --db_file $DB; \
          sacct -j \$SLURM_JOB_ID -o JobID,Elapsed,MaxRSS,ReqMem,AllocCPUS")
j3=$(sbatch "${COMMON[@]}" --mem=32G --job-name=expert_search --dependency=afterok:$j2 \
  --output="$RUN/logs/expert_search.%j.log" \
  --wrap="set -e; cd $RUN; $MM run -n $X expert search -i $RUN/expert_input.h5 -m $MODEL -o $RUN/search_output -g -1; \
          sacct -j \$SLURM_JOB_ID -o JobID,Elapsed,MaxRSS,ReqMem,AllocCPUS")
echo "build=$j1 convert=$j2 search=$j3" | tee -a "$RUN/logs/job_ids.txt"

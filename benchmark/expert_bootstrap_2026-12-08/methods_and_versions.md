# Methods and versions

## Code

| Item | Value |
|---|---|
| Analysis repo | `Finn-Lab/trapiche-manuscript-analyses` |
| Benchmark notebook reused | `02.2_FIGURE_2.ipynb` (cells 24–27 ONN4MST parsing, 38 intersection, 43–48 pair collapse, 50/55 metrics, 60 CAFA, 74–80 PR plot) |
| Trapiche tool repo | `Finn-Lab/trapiche` HEAD at analysis time `f13af2bbcafad2d45f80f5e226301c6fa0b53811` (v1.1.5). **Trapiche was not rerun.** The predictions are the committed outputs in `DATA/BENCHMARK/`; their files do not record the Trapiche version used |
| ONN4MST | v0.2 predictions as committed (`DATA/BENCHMARK/ONN4MST/RESULTS/`, CPU mode `-g 0 -s 0`). Not rerun |
| EXPERT | `HUST-NingKang-Lab/EXPERT` tag `v0.2` = `fe2025047403b9850383732ea98e24be3ac477d9` (2020-11-03); installed from the release wheel `expert-0.2_cpu-py3-none-any.whl` as the README says |
| EXPERT model | `general_model.tgz` from release `v0.2-m` (README link), sha256 `a0591232e5bfe6f940077fd23ec16fcb8158bae0b7dcf42a06d002d2a35ef884`; 131 biome labels in layers 2–6 |
| NCBI taxonomy for EXPERT | ete3 sqlite built from `taxdmp_2020-11-01.zip` (NCBI taxdump_archive). sha256 in `four_methods/expert_run/` |
| Trapiche models | Not touched |

## Environment

Python 3.9.25 venv (`bootstrap_venv`); full `pip freeze` in `environment_bootstrap_venv.txt`.
Key packages: cafaeval 1.3.0, numpy 2.0.2, pandas 2.3.3, scikit-learn 1.6.1, scipy 1.13.1,
matplotlib 3.9.4, seaborn 0.13.2.

The cafaeval version used for the stored manuscript CAFA results is not recorded.
cafaeval 1.3.0 reproduces the stored `ANALYSIS/CAFA_EVAL_RESULTS/evaluation_all.tsv` for
the three methods at every threshold, within its 3-decimal rounding (max |diff| 0.0005).

## EXPERT environment

micromamba 2.10.0 (standalone binary), env `expert_v0.2`: conda-forge python 3.8.3 + pip.
The pip packages are pinned exactly as in EXPERT's `environment.yaml`
(`four_methods/requirements_pinned_from_environment_yaml.txt`: tensorflow-cpu 2.3.1,
numpy 1.18.5, pandas 1.1.3, h5py 2.10.0, tables 3.6.1, ete3 3.1.2, scikit-learn 0.23.2,
...), plus pip 20.2.3 (newer pip rejects the wheel's file name) and seaborn 0.11.0 /
matplotlib 3.3.2 (the wheel pulls unpinned recent versions that need numpy ≥ 1.20).
Exports: `four_methods/environment_expert_v0.2.yml` (conda part) and
`four_methods/environment_expert_v0.2_pip_freeze.txt`.

## Bootstrap settings

| Setting | Value |
|---|---|
| Replicates | 1,000 study-level + 1,000 sample-level |
| Seed | `20261208`; `numpy.random.SeedSequence(20261208).spawn(4)` → streams for pair/study, CAFA/study, pair/sample, CAFA/sample |
| Draws | Saved in `intermediate/bootstrap_draws.npz` |
| `PYTHONHASHSEED` | `0` for every script (needed for the pair metric to be deterministic; see REPORT.md) |
| CI | 95% percentile |
| SE | SD of replicates (ddof = 1) |
| p-value | 2 × min(P(d ≤ 0), P(d ≥ 0)) over replicates, capped at 1 |

## CAFA settings

The `cafa_eval()` defaults are used, as in notebook cell 60: is_a/part_of,
`prop='max'`, `norm='cafa'`, thresholds 0.01–0.99 (step 0.01), orphans kept, and macro
precision/recall over samples. Fmax is the first maximum of F over thresholds with
coverage > 0, matching `idxmax` in cafaeval.

## SLURM jobs

| Job ID | What | Node | Wall time | Max RSS | Reserved |
|---|---|---|---|---|---|
| 49834389 | `run_bootstrap.sbatch`, original 3-method analysis, commit `d4f0fd5` | compute-node | 00:01:42 | 390 MB | 8 GB |
| 49838753 | unpack `DATA/BENCHMARK/TAXONOMY_FILES` + `DATA/COMPUTE_BENCHMARK` (not tracked in git) | compute-node | 00:02:13 | 10 MB | 4 GB |
| 49841423 | EXPERT smoke test on EXPERT's example data (srun) | compute-node | 00:00:09 | – | 8 GB |
| 49842814 | EXPERT count-matrix build (`expert/01_build_expert_countmatrix.py`) | compute-node | 00:00:36 | 2.14 GiB | 16 GiB |
| 49842815 | `expert convert --in-cm` | compute-node | 00:00:25 | 3.39 GiB | 32 GiB |
| 49842816 | `expert search -g -1` | compute-node | 00:00:13 | 2.74 GiB | 32 GiB |
| 49844099 | four-method bootstrap, **failed** (KeyError in subset counting; fixed in `8dd5cc0`) | compute-node | 00:00:06 | – | 8 GB |
| 49845765 | `run_bootstrap.sbatch`, four-method analysis (EXPERT_KEY=expert_0.5), commit `8dd5cc0` | compute-node | 00:02:08 | 398 MB | 8 GB |

EXPERT jobs: dual AMD EPYC 9555 nodes (checked with lscpu), 1 core each. Logs: `four_methods/logs/`.

Log: `logs/bootstrap_49834389.log`. Figures (`04_figures.py`) were made interactively on
the login node; this is a light job.

## Exact commands (EXPERT)

```bash
# install (README: "pip install .../v0.2/expert-0.2_cpu-py3-none-any.whl; expert init")
E=$PWD/expert_install   # any working directory
export MAMBA_ROOT_PREFIX=$E/mamba_root PIP_CACHE_DIR=$E/pip_cache
micromamba create -n expert_v0.2 -c conda-forge --override-channels python=3.8.3 pip
micromamba run -n expert_v0.2 pip install -r requirements_pinned_from_environment_yaml.txt
micromamba run -n expert_v0.2 python -m pip install pip==20.2.3
micromamba run -n expert_v0.2 pip install https://github.com/HUST-NingKang-Lab/EXPERT/releases/download/v0.2/expert-0.2_cpu-py3-none-any.whl
micromamba run -n expert_v0.2 pip install seaborn==0.11.0 matplotlib==3.3.2
HOME=$E/home micromamba run -n expert_v0.2 expert init          # current NCBI -> unusable, see REPORT
# NCBI taxonomy of 2020-11-01
curl -O https://ftp.ncbi.nlm.nih.gov/pub/taxonomy/taxdump_archive/taxdmp_2020-11-01.zip
unzip taxdmp_2020-11-01.zip names.dmp nodes.dmp merged.dmp -d unz && tar -czf taxdump_2020-11-01.tar.gz -C unz .
python -c "from ete3 import NCBITaxa; NCBITaxa(dbfile='taxa.sqlite', taxdump_file='taxdump_2020-11-01.tar.gz')"
# model
wget -c https://github.com/HUST-NingKang-Lab/EXPERT/releases/download/v0.2-m/general_model.tgz && tar zxvf general_model.tgz
# run (from repo root; submits build -> convert -> search)
PY=... MM=... TAXROOT=... RUN=... DB=.../taxa.sqlite MODEL=.../general_model \
  benchmark/expert_bootstrap_2026-12-08/scripts/expert/submit_expert.sh
#   which runs: expert convert -i inputList -o expert_input.h5 --in-cm --db_file $DB
#               expert search -i expert_input.h5 -m $MODEL -o search_output -g -1
# post-processing (repo root)
python scripts/expert/02_parse_expert_predictions.py --search-output $RUN/search_output --out four_methods/inputs
python scripts/expert/04_build_four_method_inputs.py
python scripts/expert/05_choose_expert_threshold.py          # -> expert_0.5
BENCH_ANALYSIS=four_methods EXPERT_KEY=expert_0.5 PY=... sbatch --export=ALL scripts/run_bootstrap.sbatch
BENCH_ANALYSIS=four_methods EXPERT_KEY=expert_0.5 python scripts/04_figures.py
python scripts/expert/06_confusion_matrices.py
python scripts/expert/07_compute_resources.py --archive $ARCHIVE --expert-logs four_methods/logs
micromamba run -n expert_v0.2 python scripts/expert/03_mapping_coverage.py --cm $RUN/expert_countmatrix.tsv --db $DB --out $RUN
```

## Exact commands (bootstrap, original analysis)

```bash
cd trapiche-manuscript-analyses
python3 -m venv ../bootstrap_venv
../bootstrap_venv/bin/pip install numpy pandas scikit-learn cafaeval matplotlib seaborn tabulate
PY=$(cd .. && pwd)/bootstrap_venv/bin/python sbatch benchmark/expert_bootstrap_2026-12-08/scripts/run_bootstrap.sbatch
../bootstrap_venv/bin/python benchmark/expert_bootstrap_2026-12-08/scripts/04_figures.py
```

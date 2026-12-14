# EXPERT comparator + bootstrap CIs for the Figure 2b benchmark (2026-12-08)

EXPERT v0.2 (general model) added as a comparator, and study-level (cluster)
bootstrap CIs, paired method comparisons and a sample-level sensitivity check
computed for ONN4MST, EXPERT, Trapiche taxonomy-only and Trapiche taxonomy + text.

| Folder | Contents |
|---|---|
| `./` (root) | three-method analysis on the original subset (4,468 / 5,268 samples) |
| `four_methods/` | **main results**: four methods on the new intersection (4,459 / 5,244), EXPERT confusion matrices, `compute_resources.csv`, `expert_unmapped_labels.csv`, EXPERT env exports and logs |
| `four_methods/inputs/` | EXPERT predictions, compiled predictions incl. EXPERT, CAFA input files |
| `four_methods/expert_run/` | EXPERT input build and feature-mapping logs |

Start with `REPORT.md`. Versions, commands, job IDs and seeds are in
`methods_and_versions.md`.

## Rerun

From the repository root:

```bash
# 1. environment (Python 3.9; exact pins in environment_bootstrap_venv.txt)
python3 -m venv bootstrap_venv
bootstrap_venv/bin/pip install -r benchmark/expert_bootstrap_2026-12-08/environment_bootstrap_venv.txt

# 2. everything except the figures (about 2 min, 1 CPU, <0.5 GB)
PY=$PWD/bootstrap_venv/bin/python sbatch benchmark/expert_bootstrap_2026-12-08/scripts/run_bootstrap.sbatch

# 3. figures
bootstrap_venv/bin/python benchmark/expert_bootstrap_2026-12-08/scripts/04_figures.py
```

Every script re-executes itself with `PYTHONHASHSEED=0` (see REPORT.md,
"Hash-seed dependence"). Results are identical between runs.

| Script | Does | Writes |
|---|---|---|
| `scripts/common.py` | Notebook metric code (verbatim pair-metric functions; per-sample decomposition of cafaeval) | – |
| `scripts/01_point_estimates.py` | Rebuilds both evaluation sets, point estimates, checks CAFA aggregation against `cafa_eval()` (to 1e-9) and the stored `ANALYSIS/CAFA_EVAL_RESULTS/evaluation_all.tsv` (to 3 dp); exits non-zero if a check fails | `subset_counts.csv`, `intermediate/` |
| `scripts/02_bootstrap.py` | 1,000 study-level + 1,000 sample-level replicates | `pair_metrics_ci.csv`, `cafa_metrics_ci.csv`, `paired_differences.csv`, `per_biome_pair_f1_ci.csv`, `sample_vs_study_bootstrap.csv` |
| `scripts/03_hashseed_sensitivity.py` | Pair-metric point estimates under PYTHONHASHSEED 0–99 | `hashseed_sensitivity*.csv` |
| `scripts/04_figures.py` | Figure 2b with 95% CIs | `figures/` |

Inputs are all tracked in git: `DATA/BENCHMARK/compiled_trapiche_onn4mst_predictions.json`,
`DATA/BENCHMARK/01.0_unseen_dataset_metadata_and_onn4mst_predictions.tsv`,
`DATA/BENCHMARK/OBO_FORMAT_FILES/` and `DATA/trapiche_amendments*`.

## Output columns

- `*_metrics_ci.csv`: `point` = full-data estimate; `ci_low`/`ci_high` = 2.5/97.5
  percentiles; `boot_se` = SD of the replicates; `boot_mean` = their mean.
- `paired_differences.csv`: `point_diff` = full-data difference (A − B);
  `mean_diff`/CI/SE from the paired replicates; `p_boot_two_sided` =
  2 × min(P(d ≤ 0), P(d ≥ 0)) capped at 1 (`p_report` shows `<0.001` when no
  replicate crosses zero).
- `per_biome_pair_f1_ci.csv`: `n_reps_with_pair` = replicates in which that pair
  had at least one true sample; the CI uses only those.
- `intermediate/bootstrap_draws.npz`: the study draw counts for every replicate.

## EXPERT run

See `methods_and_versions.md` ("Exact commands (EXPERT)") for the full sequence.
The scripts are in `scripts/expert/`:

| Script | Does |
|---|---|
| `01_build_expert_countmatrix.py` | MGnify v5 OTU tables -> EXPERT `--in-cm` count matrix (runs pooled per sample) |
| `submit_expert.sh` | SLURM: build -> `expert convert --in-cm` -> `expert search -g -1` on dual EPYC 9555 nodes |
| `02_parse_expert_predictions.py` | ONN4MST-style top lineage at thresholds 0.5/0.1/-1, mapping to the amended ontology, unmapped-label table |
| `03_mapping_coverage.py` | (EXPERT env) fraction of reads and taxa that reach EXPERT's genus features |
| `04_build_four_method_inputs.py` | notebook cells 38-39 on the new intersection, into `four_methods/inputs/` |
| `05_choose_expert_threshold.py` | EXPERT threshold by ONN4MST's rule (best CAFA Fmax) -> 0.5 |
| `06_confusion_matrices.py` | Supplementary Figure 4-style matrices (EXPERT; ONN4MST 0.5 on the same samples) |
| `07_compute_resources.py` | Supplementary Table 1 with an EXPERT column |

For the four-method analysis, the core scripts (01-04) are run with
`BENCH_ANALYSIS=four_methods EXPERT_KEY=expert_0.5`.

## Figures for the manuscript

EXPERT is the comparator in the figures; ONN4MST is reported in the text and
supplementary tables. All manuscript figures are in `four_methods/figures_manuscript/`
and use the four-method evaluation set (pair 4,459 samples / 87 studies; CAFA 5,244 / 91),
so figure and text numbers come from the same samples:

| File | Manuscript item |
|---|---|
| `Figure_2a_left_trapiche_taxo_confusion_matrix*`, `Figure_2a_right_trapiche_full_confusion_matrix*` | Figure 2a |
| `Figure_2b_ci*` (EXPERT, Trapiche taxonomy only, Trapiche taxonomy + text) | Figure 2b |
| `SuppFig4_style_expert_confusion_matrix*` | Supplementary Figure 4 |
| `SuppFig4_style_onn4mst_0.5_confusion_matrix*` | optional, if ONN4MST's matrix is also shown |

Rebuild: run `run_bootstrap.sbatch` with `BENCH_ANALYSIS=four_methods EXPERT_KEY=expert_0.5`,
then `run_figures_expert.sbatch` (SLURM 49862150 and 49862151; the rerun reproduced every
committed CSV exactly). `figures/` (three methods with ONN4MST) and `four_methods/figures/`
(all four methods) are kept as analysis records.

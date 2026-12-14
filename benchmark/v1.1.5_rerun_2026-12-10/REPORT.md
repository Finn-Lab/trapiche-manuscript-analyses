# Trapiche v1.1.5 rerun: comparison with the analyses in the manuscript (2026-12-10)

Check that the archived release, v1.1.5, reproduces every Trapiche result in the manuscript.

## Versions before this rerun

| Analysis | Trapiche version used |
|---|---|
| Benchmark (Fig 2, Supp Fig 4, Supp Tables 1-2) | Run of 2025-11-07 (env `trapiche_cpu`, pre-v1.0.4; exact version not recorded). Methods said v1.1.3 |
| MGnify re-annotation (Fig 3, Supp Figs 3, 5, 6) | v1.1.3 (2026-09-28, `TOOLS/AD_HOC/13_run_trapiche_v1.1.3.sbatch`) |

## Code and models

- v1.1.3 -> v1.1.5 (`git diff v1.1.3 v1.1.5 -- trapiche`): default Hugging Face repo names
  (`SantiagoSanchezF/*` -> `microbiome-informatics/*`) plus licence headers. No other change.
- The Hugging Face repos were transferred, not copied (old names redirect). Model files have not
  changed since 2025-10-18; the last commit (2025-11-01, classifier-taxonomy) only added
  `mgnify_sample_vectors_metadata_v1.0.tsv`. Snapshots used: text 71158ea1, vectoriser 8685716e
  (the same snapshot the 2025-11-07 benchmark run loaded), taxonomy e532a3de.

## Environment

`env_trapiche_v1.1.5_cpu`: Python 3.11, `trapiche[cpu] @ git+https://github.com/Finn-Lab/trapiche@v1.1.5`,
torch 2.8.0+cpu, then every package pinned to the v1.1.5 `uv.lock` (`pip check` clean).
`pip freeze`: `env_trapiche_v1.1.5_cpu_pip_freeze.txt`.

## 1. Benchmark rerun (6,050 samples)

`scripts/01_build_input.py` (same records; checks the taxonomy files), `scripts/02_run_trapiche_v1.1.5.sbatch`
(job 50902245; same flags as 2025-11-07: `--disable-minimal-result --sample-study-text-heuristic`,
built-in text classifier, 1 core, 76 GB; node compute-node, AMD EPYC 9555, the EXPERT node type),
`scripts/03_build_compiled.py`, `scripts/07_compare_benchmark_predictions.py`, then
`run_bootstrap.sbatch` with `BENCH_ANALYSIS=v115` (job 50903870).

- Same predicted lineage for all 6,024 samples with a prediction, taxonomy-only and full
  (`analysis/benchmark_old_vs_v1.1.5_predictions.csv`). Score differences are float noise:
  max 7.7e-7 (taxonomy) and 6.0e-6 (full).
- Same evaluation sets (CAFA 5,244 / 91; pair 4,459 / 87).
- `pair_metrics_ci.csv`, `cafa_metrics_ci.csv`, `paired_differences.csv`, `per_biome_pair_f1_ci.csv`,
  `subset_counts.csv`, `sample_vs_study_bootstrap.csv`, `hashseed_sensitivity_summary.csv` and
  `intermediate/pair_eval_table.tsv` are byte-identical to `../expert_bootstrap_2026-12-08/four_methods/`.
  Figure 2, Supplementary Figure 4, Supplementary Table 2 and the benchmark partial-credit F1 (0.85)
  are unchanged.

Compute (Supplementary Table 1, Trapiche column), from the job report:

| | 2025-11-07 run | v1.1.5 rerun |
|---|---|---|
| Wall time | 0:25:11 (0.42 h) | 0:04:30 (0.075 h) |
| Peak memory | 41.16 GiB | 34.04 GiB |
| Reserved memory | 76 GiB | 76 GiB |
| Node | compute-node | compute-node (AMD EPYC 9555) |

## 2. MGnify re-annotation check (subset)

`scripts/04_select_mgnify_chunks.py`: the 42 v1.1.3 input chunks that hold the 267 curated samples,
plus one random chunk (chunk_180, seed 20261210); 43 of 187 chunks, 86,000 (study, sample) pairs (23%).
Whole chunks are rerun because the sample-over-study text heuristic works within the input.
`scripts/05_run_mgnify_subset.sbatch` (array 50906166, the v1.1.3 settings) on the unchanged
v1.1.3 chunk files (with their original taxonomy files).
`scripts/06_compare_mgnify.py`, `scripts/08_check_confidence_flag.py`.

- 86,000/86,000 records matched; 0 records with any label difference in any prediction field
  (final, final GOLD, constrained, raw, top-prediction dicts, text project/sample/combined).
- Largest score difference: 1.9e-5 (final), 9.7e-5 (text). Community vectors: 7.6e-7.
- Confidence status (score >= 0.01): identical for all 83,657 predicted records, including the
  273 records of the 267 curated samples (`analysis/mgnify_subset_confidence_flag_check.txt`).

## Conclusion

v1.1.5 reproduces every prediction used in the manuscript. The benchmark tables are
byte-identical after the rerun; the MGnify re-annotation gives identical labels and confidence calls
on a 23% subset that includes every curated sample. Only the Trapiche compute figures change.
The manuscript therefore reports v1.1.5 throughout. The MGnify re-annotation was run with v1.1.3,
which differs from v1.1.5 only in the model download location; Supplementary Table 1 uses the
v1.1.5 compute figures.

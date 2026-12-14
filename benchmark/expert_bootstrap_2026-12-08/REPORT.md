# EXPERT as a third comparator + study-level bootstrap CIs (2026-12-08)

Four methods: ONN4MST v0.2, EXPERT v0.2 (general model), Trapiche taxonomy-only,
and Trapiche taxonomy + text. All CIs are 95% percentile intervals from 1,000
study-level bootstrap replicates (seed 20261208), using the same draws for every
method. Main results: `four_methods/`. Three-method results on the original
subset: folder root.

## Headline numbers (four-method set; study-level 95% CI)

| Method | Pair P | Pair R | Pair F1 | CAFA P | CAFA R | CAFA Fmax |
|---|---|---|---|---|---|---|
| ONN4MST | 0.61 (0.46–0.70) | 0.32 (0.23–0.37) | 0.42 (0.32–0.47) | 0.78 (0.70–0.86) | 0.76 (0.68–0.83) | 0.77 (0.69–0.84) |
| EXPERT | 0.58 (0.43–0.67) | 0.36 (0.26–0.40) | 0.45 (0.34–0.49) | 0.77 (0.68–0.85) | 0.78 (0.69–0.85) | 0.78 (0.69–0.85) |
| Trapiche, taxonomy only | 0.64 (0.52–0.71) | 0.47 (0.38–0.53) | 0.54 (0.45–0.59) | 0.79 (0.70–0.86) | 0.80 (0.73–0.86) | 0.79 (0.72–0.86) |
| Trapiche, taxonomy + text | 0.87 (0.79–0.90) | 0.75 (0.67–0.85) | 0.80 (0.73–0.87) | 0.89 (0.81–0.94) | 0.82 (0.73–0.88) | 0.85 (0.77–0.91) |

Pair metric: 4,459 samples / 87 studies. CAFA: 5,244 samples / 91 studies. For every
method, Fmax is at τ = 0.01.

## Paired differences

| Comparison (A − B) | Pair F1: diff (95% CI), p | CAFA Fmax: diff (95% CI), p |
|---|---|---|
| Taxonomy + text − taxonomy only | **+0.26 (0.20, 0.36)**, < 0.001 | +0.06 (−0.01, 0.11), 0.080 |
| Taxonomy only − ONN4MST | **+0.12 (0.04, 0.20)**, 0.002 | +0.03 (−0.02, 0.07), 0.22 |
| Taxonomy only − EXPERT | **+0.10 (0.03, 0.19)**, 0.006 | +0.02 (−0.01, 0.05), 0.26 |
| Taxonomy + text − ONN4MST | **+0.38 (0.31, 0.49)**, < 0.001 | **+0.08 (0.02, 0.14)**, 0.012 |
| Taxonomy + text − EXPERT | **+0.36 (0.29, 0.49)**, < 0.001 | **+0.07 (0.02, 0.14)**, 0.010 |
| EXPERT − ONN4MST | +0.03 (−0.03, 0.06), 0.46 | +0.01 (−0.01, 0.02), 0.54 |

Bold = the CI excludes 0. The p-values are bootstrap estimates
(2 × min(P(d ≤ 0), P(d ≥ 0))), not exact tests; the smallest reportable value is
< 0.001. Precision and recall differences are in `paired_differences.csv`.
Summary: Trapiche's advantage on the biome-pair metric is clear against both
comparators. In the hierarchical CAFA evaluation, only full Trapiche separates
from ONN4MST and EXPERT. EXPERT and ONN4MST cannot be told apart.

The sample-level bootstrap gives intervals 3–11× narrower
(`sample_vs_study_bootstrap.csv`), so the study-level CI is the conservative one.
Per-biome-pair F1 CIs are in `per_biome_pair_f1_ci.csv`. Each pair has only 2–12
studies, so these intervals are very wide.

## Evaluation subset

| Set | Samples | Studies |
|---|---|---|
| Independent test set / with MGnify v5 taxonomy | 9,382 / 6,050 | 94 / 93 |
| CAFA set: 3 methods → 4 methods | 5,268 → **5,244** | 91 → 91 |
| Pair set: 3 methods → 4 methods (manuscript: 4,422 / 87) | 4,468 → **4,459** | 87 → 87 |

EXPERT alone removes 24 CAFA-set samples (8 studies) and 9 pair-set samples
(7 studies). In those samples, no EXPERT layer-2 label reaches probability 0.5.
Adding EXPERT changes the other methods' results by at most 0.002.

## Compute (same 6,050 samples; Supplementary Table 1 rules; GiB = 2^30 B)

| | ONN4MST | Trapiche | EXPERT |
|---|---|---|---|
| SLURM jobs | 27 | 1 | 3 |
| Total wall time | 7.46 h | 0.42 h | 74 s (0.021 h) |
| Peak memory (max over jobs) | 22.2 GiB | 41.2 GiB | 3.4 GiB |
| Reserved memory (max) | 36 GiB | 76 GiB | 32 GiB |
| Memory × wall time | 32.4 GiB·h | 17.3 GiB·h | 0.055 GiB·h |
| Throughput | 811 samples/h | 14,414 samples/h | 294,324 samples/h |

EXPERT needed no sharding. Its 3 jobs are: our count-matrix build (36 s),
`expert convert` (25 s) and `expert search` (13 s). Without the build step, the
total is 38 s. The reserved memory is the SLURM request; peak use was 3.4 GiB.

## Problems and deviations (all also in methods_and_versions.md)

1. **NCBI taxonomy.** EXPERT v0.2 gives all-zero features (and identical
   predictions for every sample) with today's NCBI taxonomy. This happens even on
   EXPERT's own example data, because NCBI renamed the rank `superkingdom` to
   `domain` in 2025. We built `expert init`'s ete3 database from the NCBI taxdump
   archive of 2020-11-01, the month of the v0.2 release. No EXPERT code was
   changed.
2. **Pins.** The v0.2 wheel installs only with pip ≤ 20.x (pinned to 20.2.3, as in
   EXPERT's environment.yaml). It pulls an unpinned modern seaborn that is
   incompatible with numpy 1.18.5, so we pinned seaborn 0.11.0 and
   matplotlib 3.3.2.
3. **6,050, not 9,382 samples.** Only 6,050 test-set samples have MGnify v5 taxonomy
   files. No taxonomy-based method can run on the other 3,332.
4. **Input conversion.** MGnify v5 files all carry the column header `SSU_rRNA`, so
   EXPERT's per-file mode loses sample IDs. We built the documented `--in-cm`
   matrix instead, with the same row filter. The 110 multi-run samples are pooled
   (as Trapiche's input is); ONN4MST kept whichever run was read last.
   All 11,947 taxonomy strings are found in NCBI. 2,642 of them do not reach an
   EXPERT genus feature, but they hold only 0.4% of reads (median per-sample
   coverage 99.97%).
5. **EXPERT top prediction.** We used ONN4MST's parser logic: greedy path, deepest
   layer ≥ threshold. The `Unknown` output column is excluded. The threshold (0.5)
   was picked by ONN4MST's own rule, best CAFA Fmax: 0.776 at 0.5 vs 0.764 at 0.1.
   All 131 EXPERT labels map to the amended ontology (`expert_unmapped_labels.csv`
   is empty). As for ONN4MST, CAFA receives one term per sample. Per-layer
   probabilities are saved in `four_methods/inputs/`.
6. **Hash-seed dependence of the pair metric** (unchanged from the three-method
   report). The notebook's `list(set)[0]` collapse makes the pair results vary
   between runs. Over 100 seeds, full Trapiche F1 ranges 0.80–0.84 and EXPERT
   0.447–0.455. Seed 0 is fixed (chosen in advance). The ranking of Trapiche vs
   ONN4MST never changes.
7. **The 4,422 subset cannot be rebuilt.** The text-model prediction file is missing
   from git and the archive. The manuscript's CAFA numbers use the 5,268 set, not
   the pair subset.
8. **Hardware is not fully comparable.** EXPERT ran on dual AMD EPYC 9555 nodes, as
   the manuscript states. However, the archived ONN4MST and Trapiche logs show 19
   older `compute-node` nodes; the 2 still listed are Intel Ice Lake. The
   archived Trapiche log (25 min 11 s, 41.16 GiB) also does not match the
   notebook's stored summary (0.457 h, 41.14 GB). The log was apparently
   overwritten by a later run.
9. **Supplementary Figure 4 source.** In the repo, the ONN4MST "0.5" confusion
   matrix file was overwritten by the 0.1 plot (notebook cell 51 saves both to
   one path). The new `four_methods/figures/SuppFig4_style_onn4mst_0.5_*` shows the
   0.5 version on the same samples as EXPERT.

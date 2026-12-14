# Figure 3c: why Trapiche v1.0.4 and v1.1.2 results differ

Scope: the six Figure 3c projects (PRJNA355323, PRJEB14822, PRJEB15194, PRJEB18644, PRJEB5714,
PRJEB6345), 2,963 (study, sample) pairs. Compared: `02.3_FIGURE_3.ipynb` (original, trapiche v1.0.4)
vs `02.3_FIGURE_3_v1.1.2.ipynb` (trapiche v1.1.2, MGnify-all run; not kept in this repository). Date: 2026-09-28.

## Summary

600 / 2,963 samples (20%) change their Figure 3c term (top `final_selected_prediction_GOLD`,
trimmed to 4 levels). Every one of them is explained by two causes:

| cause | type | Fig 3c terms changed |
|---|---|---|
| **Sample text assembled in a different field order** (`NAME. ALIAS. DESC` instead of `DESC. NAME. ALIAS`) | input | **551** |
| **"Candidatus" genus parsing regression** in trapiche ≥ v1.1.0 | code | **51–58** |
| Trailing period on project text | input | 1 |
| Different taxonomy file sets (208 samples) | input | 0 |
| All other v1.0.4 → v1.1.2 code changes (text batching, PR #15 stale-variable fix, refactors) | code | 0 |

(Causes overlap slightly, so rows sum to more than 600.)

- **Input effect ≈ 92%** of the changes, almost entirely the sample-text field order.
- **Code effect ≈ 9%**, entirely one regression: with the v1.0.4 Krona parsing restored, v1.1.2
  reproduces v1.0.4 exactly (0 / 2,963 differences on the same input).
- Both notebooks' outputs are reproduced exactly by re-running (v1.0.4 on the original input,
  v1.1.2 on the new input: 0 differences each), so there is no non-determinism or hidden state involved.
- **Notebook logic is not a factor for Fig 3c**: both notebooks select the same 2,963 pairs and apply
  the same term normalisation.

The regression and the text-order change affect the whole v1.1.2 MGnify-all run
(`ANALYSIS/MGNIFY_ALL_SAMPLES/trapiche_v1.1.2_mgnify_all_results.ndjson`), so Figures 3a/3b built from it
are affected too (not quantified here).

## Method

Four matched inputs were built from the records actually fed to each run
(`TOOLS/AD_HOC/11_build_fig3c_version_inputs.py`), each carrying both path keys
(`taxonomy_files_paths` for v1.0.x, `sample_taxonomy_paths` for v1.1.x):

| input | project text | sample text | taxonomy files |
|---|---|---|---|
| A | original | original | original (`SCRATCH/trapiche_tmp`) |
| B | new | new | new (MGnify-all run) |
| C | original | original | new |
| D | new | original | new |

They were run through trapiche v1.0.3, v1.0.4, v1.1.2 and a diagnostic v1.1.2 with the v1.0.4
Candidatus parsing restored (`TOOLS/AD_HOC/11_run_fig3c_version_matrix.sbatch`,
`12_run_fig3c_followup.sbatch`, `12_trapiche_v1.1.2_candidatus_patched.py`), all with
`--disable-minimal-result --sample-study-text-heuristic` and the same HF model snapshots.
Comparison: `TOOLS/AD_HOC/12_compare_fig3c_versions.py`.

Key comparisons (Fig 3c terms changed / 2,963):

| comparison | changed |
|---|---|
| original notebook vs v1.1.2 notebook | 600 |
| original vs re-run v1.0.4 on A | **0** |
| v1.1.2 notebook vs re-run v1.1.2 on B | **0** |
| original vs re-run v1.0.3 on A | 109 |
| v1.0.4 vs v1.1.2, input A | 51 |
| v1.0.4 vs v1.1.2, input B | 58 |
| v1.0.4 vs v1.1.2-Candidatus-patched, input A | **0** |
| v1.1.2: A → C (taxonomy files only) | 0 |
| v1.1.2: C → D (project trailing period only) | 1 |
| v1.1.2: D → B (sample text order only) | 551 |

## Finding 1: sample text field order (input, 551 samples)

The v1.1.2 input builders joined the sample text as sample name, alias, description, whereas the
original pipeline used description, name, alias. The content is identical (verified: same segment set for all
2,963 samples); only the order differs, e.g.

```
original: Wu Kai Sha living room air, Summer. WKS1LRSUM. WKS1LRSUM
new:      WKS1LRSUM. WKS1LRSUM. Wu Kai Sha living room air, Summer
```

Sample texts are short (≤ 10 words), so this is not truncation: the text classifier is order-sensitive,
and sample-level predictions are low-confidence (often 0.01–0.2, around the 0.01 threshold), so
reordering changes the sample label set for 1,296 samples. Through the sample/study heuristic this
changes the text constraint on the taxonomy model and hence the final term for 551 samples.
Project-level text predictions keep the same labels everywhere.

## Finding 2: "Candidatus" parsing regression (code, 51–58 samples)

MGnify Krona TSVs write these taxa with underscores, e.g.
`g__Candidatus_Obscuribacter`.

- **v1.0.4** (`trapiche/utils.py` `krona_read`) converts `_`→space *and then* strips `"Candidatus "`,
  giving genus `Obscuribacter`.
- **v1.1.x** (`extract_taxonomic_edges_from_tsv_row`, introduced in commit `ec95452`, 2026-03-15,
  "feat(text_pred): Support text predictions by biome", first released in v1.1.0) strips
  `"Candidatus "` from the raw line *before* the underscore conversion, so it never matches;
  the node becomes `g__Candidatus Obscuribacter` and `genus_from_edges_subgraph` reduces it to genus
  **`Candidatus`**.

Effect: every Candidatus genus collapses into a single token `Candidatus`. In a test of 300 samples the
genus set differed in 264 and the community vector in 255. Raw taxonomy predictions change for ~430 samples;
the Fig 3c term changes for 51 (input A) / 58 (input B), concentrated in PRJEB15194 (44).
Restoring the v1.0.4 behaviour makes v1.1.2 identical to v1.0.4.

It also fully explains the change in the **PRJNA355323 low-probability panel** (which plots
`raw_unambiguous_prediction`): 27 / 796 raw terms change between notebooks, and 0 once the parsing is restored.

**Fix** (branch `fix/candidatus-underscore-parsing` in `software/src/trapiche`, from v1.1.2): node names are
now normalised by `_taxon_name()` (`_`→space, then strip `"Candidatus "`), with regression tests in
`test/test_taxonomy_vectorization.py`. Verified: the fixed branch reproduces v1.0.4 exactly on input A
(0 / 2,963 differences in both `final_selected_prediction_GOLD` and `raw_unambiguous_prediction`).

## Other checks (no effect on Fig 3c)

- **Taxonomy files**: 2,755 samples use byte-identical files (compared after decompression). For 208
  (193 in PRJEB5714) the original input also included a second analysis of the same run; the new input
  is a strict subset. This changes raw taxonomy output for ~30 samples but no Fig 3c term.
- **Project text**: identical except a trailing period in the original (2,125 samples). One term change.
- **PR #15 stale-variable bug** (v1.0.x): its trigger (no text label matching the top constrained term) never
  occurs in these projects (0 / 2,934; 4 / 20,333 in the whole original shallow run).
- **Text batching** (`batch_size=8` in v1.1.2): no term changes.
- **Version attribution**: the original shallow outputs were written 2025-11-07 before the v1.0.4 tag
  (2025-11-19) but are reproduced exactly by v1.0.4 and not by v1.0.3 (109 differences), so the "v1.0.4"
  label is correct (the argmax selection was already in the working tree).
- **Environment caveat**: the original conda env no longer exists; v1.0.4 was re-installed on current
  dependencies (pandas 3.0.6, transformers 4.55.4, TF 2.20). It still reproduces the original bit-for-bit
  at the term level.

## Per-project breakdown (Fig 3c terms changed)

| project | n | total | sample-text order | Candidatus | period | tax files |
|---|---|---|---|---|---|---|
| PRJNA355323 | 796 | 282 | 275 | 8 | 1 | 0 |
| PRJEB15194 | 645 | 158 | 121 | 44 | 0 | 0 |
| PRJEB6345 | 1,055 | 108 | 107 | 1 | 0 | 0 |
| PRJEB5714 | 193 | 46 | 46 | 0 | 0 | 0 |
| PRJEB14822 | 269 | 5 | 1 | 5 | 0 | 0 |
| PRJEB18644 | 5 | 1 | 1 | 0 | 0 | 0 |

Largest shifts in sunburst leaf counts (original → v1.1.2):

- **PRJNA355323**: built environment 332 → 450; human skin 118 → 52; air 54 → 22; bird digestive 32 → 10; lentic 8 → 29.
- **PRJEB15194**: soil 153 → 27; plant root 358 → 463; rhizosphere 128 → 149.
- **PRJEB6345**: microbial:bacteria 742 → 686; human digestive system 270 → 315.
- **PRJEB5714**: microbial:bacteria 115 → 149; amphibia 41 → 19.
- PRJEB14822, PRJEB18644: essentially unchanged.

Full counts: `per_project_term_counts.tsv`; mean GOLD score per term (sunburst colour): `mean_prob_by_term.tsv`.

## Follow-up

- Sample text order: the four input builders now use `txt(sm.SAMPLE_DESC, sm.SAMPLE_NAME, sm.SAMPLE_ALIAS)`;
  rebuilt texts are identical to the original Fig 3c input for 2,962 / 2,963 samples (the remaining one
  differs only by a final period).
- Candidatus parsing: fixed in trapiche v1.1.3.
- MGnify-all rerun with both fixes: `ANALYSIS/MGNIFY_ALL_SAMPLES/trapiche_v1.1.3_mgnify_all_results.ndjson`,
  figures in `02.3_FIGURE_3_v1.1.3.ipynb` (`*_v1.1.3.*`). Figure 3c terms match the original for
  2,962 / 2,963 samples (v1.1.2: 2,363), and the Figure 3b bar plot shows the same five terms as the original.
- Reordering the same metadata fields changes about 19% of Fig 3c terms, a sensitivity of the
  sample/study text heuristic.

## Files

`ANALYSIS/FIG3C_VERSION_COMPARISON/`

| file | content |
|---|---|
| `old_results_fig3c.ndjson`, `new_v1.1.2_results_fig3c.ndjson` | original notebook inputs, restricted to the 6 projects |
| `inputs/{A,B,C,D}_*.ndjson` | matched inputs |
| `outputs/trapiche_<version>__<input>.ndjson/.log` | re-runs |
| `per_sample_predictions.tsv` | per sample: Fig 3c term, score, sample text labels, raw taxonomy labels, per run |
| `agreement_matrix.tsv` | pairwise term agreement between all runs |
| `per_project_agreement.tsv` | changed counts per comparison and project |
| `per_project_term_counts.tsv`, `mean_prob_by_term.tsv` | sunburst leaf counts / mean scores per run |
| `taxonomy_file_comparison.tsv` | per sample: old vs new MGYA/files and content relation |

Software: `software/src/trapiche-v1.0.3`, `trapiche-v1.0.4` (exported from git tags),
`software/envs/trapiche_v1.0.4_cpu` (install script in `software/src/trapiche-v1.0.4_install_logs/`).

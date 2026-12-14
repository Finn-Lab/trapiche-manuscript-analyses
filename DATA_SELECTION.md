# Data selection

All samples and studies are public MGnify (https://www.ebi.ac.uk/metagenomics) or ENA records. MGnify
taxonomy files are the outputs of public MGnify analyses and can be downloaded as
`https://www.ebi.ac.uk/metagenomics/api/v1/analyses/<MGYA accession>/file/<file name>`;
`TOOLS/AD_HOC/07_download_manifest.py` downloads a list of such URLs.

Text inputs are built the same way for every set: project text = study name and abstract; sample text =
sample description, name and alias, in that order, joined with ". ".

## Shallow-study set (Figure 3)

Samples of public MGnify studies whose study biome is annotated only at the ecosystem level (biome
lineage depth below three, e.g. `root:Environmental`).

| File | Content |
|---|---|
| `DATA/CURATED_DATASET/shallow_projects_ds_ext_sample_ids.tsv` | 24,850 sample accessions |
| `DATA/CURATED_DATASET/shallow_projects_ds_metadata.tsv` | sample accession, study accession, study biome lineage, project and sample text |
| `DATA/CURATED_DATASET/shallow_projects_ds_metadata_trapiche_ready.ndjson` | Trapiche input |

Taxonomy files: per sample, the SSU and LSU OTU tables and DIAMOND protein taxonomy files of its MGnify
analyses (at most 20 per sample, chosen at random).

## Study biomes of MGnify samples (Figure 3, old panel b)

`DATA/CURATED_DATASET/all_mgnify_samples_project_lineages.tsv`: sample accession, study accession and
study biome lineage of every MGnify sample whose study biome lineage has depth three or more.

## Manual curation

`DATA/curated_ext_sample_ids.txt` lists the 412 curated sample accessions. Curation tables:
`DATA/CURATED_DATASET/ac_curation_file_samples.tsv` and
`DATA/CURATED_DATASET/project_classification_subset_final.tsv` (also in the data deposit as
`manual_curation_all_samples.tsv` and `manual_curation_projects.tsv`).

## Benchmark test set (Figure 2, Supplementary Figure 4, Supplementary Tables 1-3)

ENA amplicon metagenome studies that were not in MGnify in June 2023, labelled with their ENA-derived
biome. Run, sample and study accessions with labels: `DATA/BENCHMARK/01.0_unseen_dataset_metadata_and_onn4mst_predictions.tsv`
and, in the data deposit, `test_dataset_taxonomy.tsv`. The 6,050 samples with SSU taxonomy from the
MGnify v5.0 amplicon pipeline and their taxonomy files are listed in `DATA/BENCHMARK/01.0_unseen_dataset_taxonomy_files.ndjson`. The files
are in the data deposit (`benchmark_taxonomy_files.tar.gz`); unpack it in the repository root to get
`DATA/BENCHMARK/TAXONOMY_FILES/`.

## Re-annotation of all public MGnify samples (Figure 3, Supplementary Figures 3, 5 and 6)

Every (study, sample) pair of a public MGnify study and sample (export of 2026-09-25) with at least
one public analysis that produced taxonomy files:

1. pipeline v5.0 analyses: SSU and LSU OTU tables (`*_SSU_OTU.tsv`, `*_LSU_OTU.tsv`) and DIAMOND
   protein taxonomy (`*_diamond.tsv.gz`);
2. pairs without a v5.0 analysis: completed pipeline v4.1 or v4.0 analyses (SSU and LSU OTU tables),
   the highest version per pair.

One Trapiche record per (study, sample) pair, with all taxonomy files of the selected analyses.
372,124 pairs (363,966 samples, 3,463 studies). Their study and sample accessions and predictions are
in the data deposit (`trapiche_reannotations_mgnify_all_samples_v1.1.3.ndjson.gz`); all public
study-sample links are in `mgnify_study_sample_links.tsv`. The taxonomy files of each pair (MGnify analysis
accession, pipeline version, file type and file name; 581,299 files from 456,034 analyses) are listed in
`trapiche_reannotation_input_files_v1.1.3.tsv.gz` in the data deposit. The v1.1.3 input was built with
`TOOLS/AD_HOC/13_build_v1.1.3_rerun_input.py` and run with `TOOLS/AD_HOC/13_run_trapiche_v1.1.3.sbatch`.

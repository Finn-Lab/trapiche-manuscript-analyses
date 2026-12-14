# Trapiche manuscript analyses

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25190066.svg)](https://doi.org/10.5281/zenodo.25190066)

Code and intermediate data behind the figures and tables of
"Trapiche: Biome classification of metagenomic datasets using text and taxonomic profiles".

- Trapiche software: https://github.com/Finn-Lab/trapiche (v1.1.5, https://doi.org/10.5281/zenodo.24934493)
- Data deposit (inputs, predictions and source data for every figure and table): https://doi.org/10.5281/zenodo.24938621

## Layout

| Path | Contents |
|---|---|
| `02.1_FIGURE_1.ipynb`, `02.2_FIGURE_2.ipynb`, `02.3_FIGURE_3*.ipynb` | Original figure notebooks |
| `DATA_SELECTION.md` | How samples were selected, and the files that list their accessions |
| `03_MGNIFY_PROCESSING.md` | Trapiche and ONN4MST runs on the curated samples |
| `benchmark/expert_bootstrap_2026-12-08/` | Benchmark against ONN4MST and EXPERT with study-level bootstrap CIs (Figure 2, Supplementary Figure 4) |
| `benchmark/v1.1.5_rerun_2026-12-10/` | Benchmark and MGnify re-annotation rerun with Trapiche v1.1.5 |
| `benchmark/supp_analyses_2026-12-10/` | Text-only ablation, threshold stability, robustness, scaling (Supplementary Tables 1-3, Supplementary Figure 7) |
| `TOOLS/AD_HOC/` | Trapiche runs on MGnify, the Figure 3c version comparison, and Figure 3 (`16_figure3_confident_calls.py`) |
| `ANALYSIS/`, `DATA/`, `MATERIAL/` | Intermediate results, inputs, and figure/table outputs |
| `TOOLS/CAFA-evaluator`, `TOOLS/ONN4MST` | Upstream tools, as git submodules pinned to the versions used |

`benchmark/expert_bootstrap_2026-12-08/` and `benchmark/v1.1.5_rerun_2026-12-10/` have a `README.md` or `REPORT.md`
with the commands, versions and job IDs; the other scripts describe their inputs and outputs in their headers.
Paths are relative to the repository root. SLURM scripts are submitted from the repository root and take
software locations from environment variables (e.g. `TRAPICHE_VENV`).

## Rerunning

Clone with `git clone --recurse-submodules` to get the two tools under `TOOLS/`; archived copies of this
repository do not include them (CAFA-evaluator: https://github.com/BioComputingUP/CAFA-evaluator,
ONN4MST: https://github.com/HUST-NingKang-Lab/ONN4MST).

Python 3.9 with the pins in `benchmark/expert_bootstrap_2026-12-08/environment_bootstrap_venv.txt`.
Figure 3 and Supplementary Figures 3, 5 and 6 need only the data deposit:

```bash
PYTHONHASHSEED=0 python TOOLS/AD_HOC/16_figure3_confident_calls.py <data deposit dir>
```

Figures use Arial, or Liberation Sans from the folder in `FONT_DIR` where Arial is not installed.

## Licence

Apache-2.0 (see `LICENSE`).

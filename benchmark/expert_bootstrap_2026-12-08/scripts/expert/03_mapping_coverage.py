#!/usr/bin/env python
"""How much of each sample reaches EXPERT's model features (run in the EXPERT env).

EXPERT keeps only abundance that lands on one of the 6,006 genus-level lineages
in its packaged phylogeny.csv (expert.src.preprocessing.Transformer._extract_layers,
then a left join on the phylogeny). This script reruns that same step without the
final normalisation and reports, per sample, the fraction of reads that reaches the
model features. Per taxonomy string, it reports whether the string reaches a feature.

Usage (inside the expert_v0.2 env):
  python 03_mapping_coverage.py --cm RUN/expert_countmatrix.tsv --db TAXA.sqlite --out RUN
Writes expert_mapping_per_sample.tsv, expert_mapping_per_taxon.tsv, expert_mapping_summary.json
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from expert.CLI.CLI_utils import find_pkg_resource
from expert.src.preprocessing import Transformer

ap = argparse.ArgumentParser()
ap.add_argument("--cm", required=True)
ap.add_argument("--db", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
out = Path(a.out)

cm = pd.read_csv(a.cm, sep="\t", index_col=0).astype(np.float32)
phylo = pd.read_csv(find_pkg_resource("resources/phylogeny.csv"), index_col=0)
tm = Transformer(phylogeny=phylo, db_file=a.db)
ranks = ["superkingdom", "phylum", "class", "order", "family", "genus"]

# per sample: the same call `expert convert` makes, before its normalisation
genus = tm._extract_layers(cm, included_ranks=ranks, verbose=0)
per_sample = pd.DataFrame({"reads_total": cm.sum(axis=0), "reads_on_model_features": genus.sum(axis=0)})
per_sample["fraction_on_model_features"] = per_sample.reads_on_model_features / per_sample.reads_total
per_sample.index.name = "sample_accession"
per_sample.to_csv(out / "expert_mapping_per_sample.tsv", sep="\t")

# per taxon: identity count matrix (one column per taxon) through the same step
ident = pd.DataFrame(np.eye(len(cm), dtype=np.float32), index=cm.index,
                     columns=[f"t{i}" for i in range(len(cm))])
g_id = tm._extract_layers(ident, included_ranks=ranks, verbose=0)
reaches = (g_id.sum(axis=0) > 0).to_numpy()
per_taxon = pd.DataFrame({"taxonomy": cm.index, "reaches_model_feature": reaches,
                          "total_reads": cm.sum(axis=1).to_numpy(),
                          "n_samples_present": (cm > 0).sum(axis=1).to_numpy()})
per_taxon.to_csv(out / "expert_mapping_per_taxon.tsv", sep="\t", index=False)

f = per_sample.fraction_on_model_features
summary = {
    "n_samples": int(len(per_sample)),
    "samples_with_zero_features": int((per_sample.reads_on_model_features == 0).sum()),
    "fraction_on_model_features_median": float(f.median()),
    "fraction_on_model_features_p05": float(f.quantile(0.05)),
    "fraction_on_model_features_min": float(f.min()),
    "samples_below_50pct": int((f < 0.5).sum()),
    "n_taxonomy_strings": int(len(per_taxon)),
    "taxonomy_strings_not_reaching_features": int((~per_taxon.reaches_model_feature).sum()),
    "reads_not_reaching_features_fraction":
        float(per_taxon.loc[~per_taxon.reaches_model_feature, "total_reads"].sum() / per_taxon.total_reads.sum()),
}
(out / "expert_mapping_summary.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))

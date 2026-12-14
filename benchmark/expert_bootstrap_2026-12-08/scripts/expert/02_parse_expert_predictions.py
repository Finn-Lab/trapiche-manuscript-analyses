#!/usr/bin/env python
"""Parse EXPERT search output into the benchmark's prediction format.

Mirrors the ONN4MST parsing in 02.2_FIGURE_2.ipynb (cells 24-27):
  - hierarchical top lineage: at each layer keep only labels that start with the
    previous layer's best label (`t.startswith(prev_best)`, as in the notebook) and
    take the most probable one;
  - thresholds 0.5, 0.1 and -1: walk the layers from the top and keep the deepest
    layer whose probability is >= threshold, stopping at the first layer below it;
  - label -> amended ontology: the same `normalised_gold_onto` lookup that ONN4MST
    goes through. ONN4MST tags (`root-Host_associated-Human`) become
    `root:host_associated:human`. EXPERT labels (`root:Host-associated:Human`) give
    the same string with the notebook's normalise_trapiche_term (lower case,
    ' ' and '-' -> '_').

Deviations (also in REPORT.md):
  - EXPERT outputs an "Unknown" column per layer (contribution from unknown sources).
    It is not a biome, so it is never chosen as the top label.
  - If the chosen label cannot be mapped to the amended ontology, we back off to the
    deepest ancestor on the same path that can be mapped (keeping that layer's
    probability). Every such case is logged in expert_unmapped_labels.csv.

Writes to <out>:
  expert_unmapped_labels.csv       every EXPERT label that cannot be mapped (+ how often it was chosen)
  expert_predictions.tsv           per sample and threshold: EXPERT label, GOLD/AMND lineage, prob, layer
  compiled_predictions_with_expert.json  the committed compiled JSON + expert_{0.5,0.1,-1}
  expert_per_layer_probabilities.csv.gz  all layer outputs (long format) for later use
"""
import argparse
import json
from pathlib import Path

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--search-output", required=True, help="directory with layer-*.csv")
ap.add_argument("--out", required=True)
ap.add_argument("--compiled", default="DATA/BENCHMARK/compiled_trapiche_onn4mst_predictions.json")
args = ap.parse_args()
out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)


def normalise_trapiche_term(term):  # verbatim, notebook cell 11
    return term.lower().replace(" ", "_").replace("-", "_")


h = json.loads(Path("DATA/trapiche_ontology_hierarchy.json").read_text())
normalised_gold_onto = {normalise_trapiche_term(k): normalise_trapiche_term(v)
                        for k, v in h["gold"].items()}  # cell 14

layers = sorted(Path(args.search_output).glob("layer-*.csv"),
                key=lambda p: int(p.stem.split("-")[1]))
tabs = {p.stem: pd.read_csv(p, index_col=0) for p in layers}
samples = list(next(iter(tabs.values())).index)

# long-format copy of all probabilities
pd.concat([t.stack().rename("prob").rename_axis(["sample", "label"]).reset_index().assign(layer=k)
           for k, t in tabs.items()]).to_csv(out / "expert_per_layer_probabilities.csv.gz", index=False)

all_labels = sorted({c for t in tabs.values() for c in t.columns if c != "Unknown"})
mapped = {lab: normalised_gold_onto.get(normalise_trapiche_term(lab)) for lab in all_labels}

chosen_unmapped = {}
rows = []
compiled = json.loads(Path(args.compiled).read_text())
for s in samples:
    lineage = []  # (layer, label, prob)
    prev_best = None
    for layer, t in tabs.items():
        row = t.loc[s].drop("Unknown", errors="ignore")
        cand = [(lab, p) for lab, p in row.items() if prev_best is None or lab.startswith(prev_best)]
        if not cand:
            break
        best = max(cand, key=lambda x: x[1])
        lineage.append((layer, best[0], float(best[1])))
        prev_best = best[0]
    for th in [0.5, 0.1, -1]:
        best_i = None
        for i, (_, _, p) in enumerate(lineage):
            if p >= th:
                best_i = i
            else:
                break
        rec = {"sample": s, "threshold": th, "expert_label": None, "layer": None, "prob": None,
               "gold": None, "amnd": None, "backed_off_from": None}
        if best_i is not None:
            # back off to the deepest mappable label on the path, if needed
            j = best_i
            while j >= 0 and mapped[lineage[j][1]] is None:
                j -= 1
            if j != best_i:
                chosen_unmapped[lineage[best_i][1]] = chosen_unmapped.get(lineage[best_i][1], 0) + 1
                rec["backed_off_from"] = lineage[best_i][1]
            if j >= 0:
                layer, lab, _ = lineage[j]
                prob = lineage[best_i][2] if j == best_i else lineage[j][2]
                gold = normalise_trapiche_term(lab)
                rec.update(expert_label=lab, layer=layer, prob=prob, gold=gold,
                           amnd=normalised_gold_onto.get(gold))
                key = f"expert_{th}"
                compiled["predictions"]["GOLD"].setdefault(key, {})[s] = [gold, prob]
                compiled["predictions"]["AMND"].setdefault(key, {})[s] = [rec["amnd"], prob]
        rows.append(rec)

pred = pd.DataFrame(rows)
pred.to_csv(out / "expert_predictions.tsv", sep="\t", index=False)
(out / "compiled_predictions_with_expert.json").write_text(json.dumps(compiled))

unm = pd.DataFrame([{"expert_label": lab, "normalised": normalise_trapiche_term(lab),
                     "depth": lab.count(":"), "times_chosen_as_top_before_backoff": chosen_unmapped.get(lab, 0)}
                    for lab in all_labels if mapped[lab] is None],
                   columns=["expert_label", "normalised", "depth", "times_chosen_as_top_before_backoff"])
unm.to_csv(out / "expert_unmapped_labels.csv", index=False)

print(f"EXPERT labels: {len(all_labels)}; unmapped: {len(unm)}")
print(f"samples in EXPERT output: {len(samples)}")
for th in [0.5, 0.1, -1]:
    sub = pred[pred.threshold == th]
    print(f"threshold {th}: non-null {sub.amnd.notna().sum()}, backed off {sub.backed_off_from.notna().sum()}")

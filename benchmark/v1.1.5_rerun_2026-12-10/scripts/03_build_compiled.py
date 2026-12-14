#!/usr/bin/env python
"""Swap the Trapiche v1.1.5 predictions into the four-method benchmark inputs.

Input : outputs/unseen_dataset_trapiche_v1.1.5.ndjson (02_run_trapiche_v1.1.5.sbatch)
        ../expert_bootstrap_2026-12-08/four_methods/inputs/compiled_predictions_with_expert.json
        (ground truth, ONN4MST and EXPERT predictions, unchanged)
Output: analysis/inputs/compiled_predictions_v1.1.5.json and analysis/inputs/OBO_FORMAT_FILES/
        (same layout as four_methods/inputs, so the bootstrap scripts run with BENCH_ANALYSIS=v115)
        analysis/inputs/trapiche_text_predictions_v1.1.5.json (text-model output per sample, kept
        for the text-only ablation; not part of the compiled predictions)

Parsing follows 02.2_FIGURE_2.ipynb cell 31: trapiche_full = final_selected_prediction,
trapiche_taxo = raw_unambiguous_prediction, first (only) item; samples whose output lacks
either are left without a prediction. The intersection and OBO files follow cells 38-39.
Run from the repo root with any Python 3.
"""
import json
from pathlib import Path

B = Path("benchmark/v1.1.5_rerun_2026-12-10")
OUT = B / "analysis" / "inputs"
OUT.mkdir(parents=True, exist_ok=True)
old = json.loads(Path("benchmark/expert_bootstrap_2026-12-08/four_methods/inputs/"
                      "compiled_predictions_with_expert.json").read_text())
gold_id_map = json.loads(Path("DATA/trapiche_gold_obo_dict.json").read_text())
amend_id_map = json.loads(Path("DATA/trapiche_amendments_obo_dict.json").read_text())
h = json.loads(Path("DATA/trapiche_ontology_hierarchy.json").read_text())


def norm(term):  # cell 11
    return term.lower().replace(" ", "_").replace("-", "_")


normalised_amend_onto = {norm(k): norm(v) for k, v in h["amendments"].items()}  # cell 14

ground_truth, predictions = old["ground_truth"], old["predictions"]
for ev in ("GOLD", "AMND"):
    for m in ("trapiche_full", "trapiche_taxo"):
        predictions[ev][m] = {}

text_preds, n, n_fail = {}, 0, 0
with (B / "outputs" / "unseen_dataset_trapiche_v1.1.5.ndjson").open() as f:
    for line in f:
        r = json.loads(line)
        n += 1
        s = r["sample_accession"]
        text_preds[s] = {k: r.get(k) for k in ("text_predictions", "text_predictions_project",
                                                "text_predictions_sample")}
        try:  # cell 31
            final_l, final_p = list(r["final_selected_prediction"].items())[0]
            raw_l, raw_p = list(r["raw_unambiguous_prediction"].items())[0]
        except Exception:
            n_fail += 1
            continue
        for key, lin, p in (("trapiche_full", final_l, final_p), ("trapiche_taxo", raw_l, raw_p)):
            a = norm(lin)
            predictions["GOLD"][key][s] = (normalised_amend_onto.get(a), p)
            predictions["AMND"][key][s] = (a, p)
print(f"v1.1.5 output records {n}; without full or taxonomy prediction {n_fail}")
print({ev: {m: len(v) for m, v in d.items()} for ev, d in predictions.items()})

(OUT / "compiled_predictions_v1.1.5.json").write_text(
    json.dumps({"ground_truth": ground_truth, "predictions": predictions}, indent=2))
(OUT / "trapiche_text_predictions_v1.1.5.json").write_text(json.dumps(text_preds))

# cells 38-39
sets_list = [{k for k, v in md.items() if v[0]} for d in predictions.values() for md in d.values()] + \
    [set(ground_truth.get(ev, {}).keys()) for ev in predictions]
common = sorted(set.intersection(*sets_list))
print("common samples:", len(common))
pdir = OUT / "OBO_FORMAT_FILES"
for ev, mapper in (("GOLD", gold_id_map), ("AMND", amend_id_map)):
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / f"trapiche_ground_truth_{ev.lower()}_obo.txt").write_text(
        "\n".join(f"{s}\t{mapper[ground_truth[ev][s][0]]}" for s in common))
    for m in predictions[ev]:
        p = pdir / ev / f"{m}_predictions_{ev.lower()}_obo.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("\n".join(f"{s}\t{mapper[predictions[ev][m][s][0]]}\t{predictions[ev][m][s][1]}"
                               for s in common))

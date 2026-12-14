#!/usr/bin/env python
"""Build the four-method evaluation inputs (notebook cells 38-39), in a new folder.

Input:  four_methods/inputs/compiled_predictions_with_expert.json
Output: four_methods/inputs/OBO_FORMAT_FILES/{trapiche_ground_truth_amnd_obo.txt, AMND/*.txt}
        (GOLD files too, as in the notebook). Existing DATA/BENCHMARK files are not touched.

The intersection is the notebook's: samples with a non-null prediction from every
method in the compiled file (now including expert_0.5/0.1/-1) and a ground truth.
"""
import json
from pathlib import Path

base = Path("benchmark/expert_bootstrap_2026-12-08/four_methods/inputs")
d = json.loads((base / "compiled_predictions_with_expert.json").read_text())
ground_truth, predictions_dict = d["ground_truth"], d["predictions"]
gold_id_map = json.loads(Path("DATA/trapiche_gold_obo_dict.json").read_text())
amend_id_map = json.loads(Path("DATA/trapiche_amendments_obo_dict.json").read_text())

# cell 38 (verbatim logic)
sets_list = [set([kk for kk, vv in v.items() if vv[0]]) for method_dict in predictions_dict.values()
             for v in method_dict.values()] + [set(ground_truth.get(method, {}).keys())
                                               for method in predictions_dict.keys()]
common_samples = sorted(set.intersection(*sets_list))
print("common samples:", len(common_samples))

# cell 39 (verbatim logic, new output folder)
predictions_dir = base / "OBO_FORMAT_FILES"
predictions_dir.mkdir(parents=True, exist_ok=True)
for eval_type, mapper in [("GOLD", gold_id_map), ("AMND", amend_id_map)]:
    gt_terms = [f"{s}\t{mapper[ground_truth[eval_type][s][0]]}" for s in common_samples]
    (predictions_dir / f"trapiche_ground_truth_{eval_type.lower()}_obo.txt").write_text("\n".join(gt_terms))
    for method in predictions_dict[eval_type].keys():
        pred_terms = [f"{s}\t{mapper[predictions_dict[eval_type][method][s][0]]}\t"
                      f"{predictions_dict[eval_type][method][s][1]}" for s in common_samples]
        pred_path = predictions_dir / eval_type / f"{method}_predictions_{eval_type.lower()}_obo.txt"
        pred_path.parent.mkdir(parents=True, exist_ok=True)
        pred_path.write_text("\n".join(pred_terms))

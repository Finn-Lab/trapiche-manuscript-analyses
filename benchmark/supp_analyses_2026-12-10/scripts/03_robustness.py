#!/usr/bin/env python
"""Robustness breakdown (Supplementary Table 3): Trapiche performance by subgroup.

Metric: the per-sample partial-credit pair F1 of Figure 3a (fig3_pairs.py): precision and recall
averaged over samples, F1 their harmonic mean; 95% intervals from 1,000 study-level bootstrap
replicates within each subgroup (multinomial study draws, seed 20261210).
Configurations: taxonomy only (raw_unambiguous_prediction) and taxonomy + text (final prediction),
all calls; for taxonomy + text also the share of samples with score >= 0.01 and F1 on those.

References
- Benchmark: Figure 2's 4,459-sample pair set, Trapiche v1.1.5 (all amplicon SSU, so no input-type split).
- MGnify annotations: the Supplementary Figure 5 reference (existing MGnify biome reaching a pair,
  curated samples excluded), Trapiche v1.1.3 re-annotation (= v1.1.5, see ../v1.1.5_rerun_2026-12-10).
Subgroups
- Study description length (words in study title + abstract): <=20, 21-50, 51-100, >100.
- Biomes per study: the study's samples carry one or several reference pairs.
MGnify samples in the taxonomy model's training set (training_set_taxonomy_classifier.tsv) are excluded.
- Experiment type (MGnify only): amplicon (incl. metabarcoding), shotgun metagenomic, assembly
  (incl. hybrid), metatranscriptomic, mixed, unknown.
Run from the repo root:  PYTHONHASHSEED=0 python benchmark/supp_analyses_2026-12-10/scripts/03_robustness.py <bundle dir>
"""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, "TOOLS/AD_HOC")
sys.path.insert(0, "benchmark/expert_bootstrap_2026-12-08/scripts")
import common as C  # noqa: E402
C.ensure_hash_seed()
import fig3_pairs as FP  # noqa: E402

BUNDLE = Path(sys.argv[1])
OUT = Path("benchmark/supp_analyses_2026-12-10/robustness")
A = Path("benchmark/v1.1.5_rerun_2026-12-10/analysis")
TAU, N_BOOT, SEED = 0.01, 1000, 20261210
LEN_BINS, LEN_LABELS = [-1, 20, 50, 100, np.inf], ["<=20 words", "21-50 words", "51-100 words", ">100 words"]


def summarise(df, pred_col, score_col=None):
    pr = np.array([FP.pair_pr(t, p) for t, p in zip(df.truth_pair, df[pred_col])])
    cat = df.study.astype("category"); codes = cat.cat.codes.values; S = len(cat.cat.categories)
    w = np.random.default_rng(SEED).multinomial(S, np.full(S, 1 / S), size=N_BOOT)

    def f1_of(mask):
        n = np.bincount(codes[mask], minlength=S)
        sp = np.bincount(codes[mask], weights=pr[mask, 0], minlength=S)
        sr = np.bincount(codes[mask], weights=pr[mask, 1], minlength=S)
        P, R = sp.sum() / n.sum(), sr.sum() / n.sum()
        with np.errstate(invalid="ignore", divide="ignore"):
            pb, rb = (w @ sp) / (w @ n), (w @ sr) / (w @ n)
            fb = 2 * pb * rb / (pb + rb)
        return 2 * P * R / (P + R) if P + R else 0.0, np.nanpercentile(fb, 2.5), np.nanpercentile(fb, 97.5)

    f, lo, hi = f1_of(np.ones(len(df), bool))
    out = dict(n_samples=len(df), n_studies=S, f1=f, f1_lo=lo, f1_hi=hi)
    if score_col:
        m = (df[score_col] >= TAU).values
        out["kept_at_0.01"] = m.mean()
        out["f1_at_0.01"], out["f1_at_0.01_lo"], out["f1_at_0.01_hi"] = f1_of(m) if m.any() else (np.nan,) * 3
    return out


def breakdown(df, name, groups):
    rows = []
    for gcol in groups:
        for g, sub in [("all", df)] + list(df.groupby(gcol, observed=True)):
            if gcol != groups[0] and g == "all":
                continue
            if len(sub) < 50 or sub.study.nunique() < 3:
                continue
            row = dict(reference=name, split=gcol if g != "all" else "all", group=g)
            t = summarise(sub, "pred_taxo")
            rows.append({**row, "configuration": "Trapiche (taxonomy)", **t})
            rows.append({**row, "configuration": "Trapiche (taxonomy + text)", **summarise(sub, "pred_full", "score_full")})
    return rows


def length_bin(words):
    return pd.cut(words, LEN_BINS, labels=LEN_LABELS)


# ---- benchmark
t = pd.read_csv(A / "intermediate/pair_eval_table.tsv", sep="\t")
d = json.loads((A / "inputs/compiled_predictions_v1.1.5.json").read_text())
gt, P = d["ground_truth"]["AMND"], d["predictions"]["AMND"]
inp = {json.loads(l)["sample_accession"]: json.loads(l) for l in open("benchmark/v1.1.5_rerun_2026-12-10/inputs/unseen_dataset_input_v1.1.5.ndjson")}
bench = pd.DataFrame({"sample": t["sample"], "study": t["study"].astype(str)})
bench["truth_pair"] = [FP.pair_of(gt[s][0], True) for s in bench["sample"]]
bench["pred_full"] = [FP.pair_of(P["trapiche_full"][s][0]) for s in bench["sample"]]
bench["score_full"] = [P["trapiche_full"][s][1] for s in bench["sample"]]
bench["pred_taxo"] = [FP.pair_of(P["trapiche_taxo"][s][0]) for s in bench["sample"]]
words = pd.Series([len((inp[s].get("project_description_text") or "").split()) for s in bench["sample"]])
bench["description_length"] = length_bin(words).values
npairs = bench.groupby("study").truth_pair.nunique()
bench["biomes_per_study"] = np.where(bench.study.map(npairs) > 1, "several biomes", "one biome")
rows = breakdown(bench, "Benchmark", ["description_length", "biomes_per_study"])

# ---- MGnify annotations (Supplementary Figure 5 reference)
run = pd.read_json(BUNDLE / "trapiche_reannotations_mgnify_all_samples_v1.1.3.ndjson.gz", lines=True)
cur = pd.read_csv(BUNDLE / "manual_curation_confident_281_samples.tsv", sep="\t")
first = lambda x: next(iter(x.items())) if isinstance(x, dict) and x else (None, np.nan)  # noqa: E731
fs, rs = run.final_selected_prediction.map(first), run.raw_unambiguous_prediction.map(first)
run["pred_full"], run["score_full"] = fs.str[0].map(FP.pair_of), fs.str[1].astype(float)
run["pred_taxo"] = rs.str[0].map(FP.pair_of)
mg = run[fs.str[0].notna()].copy()
mg["truth_full"] = mg.sample_biome.where(mg.sample_biome.notna(), mg.project_biome)
mg = mg[~mg.sample_id.isin(cur.sample_accession)].copy()
mg["truth_pair"] = mg.truth_full.map(FP.gold_to_amended).map(lambda x: FP.pair_of(x, True))
mg = mg[mg.truth_pair.notna()].copy()
mg["study"] = mg.project_primary_accession.fillna(mg.project_id).astype(str)
st = pd.read_csv(BUNDLE / "mgnify_studies.tsv", sep="\t")
sw = dict(zip(st.MGYS_ACCESSION, (st.STUDY_NAME.fillna("") + " " + st.STUDY_ABSTRACT.fillna("")).str.split().str.len()))
mg["description_length"] = length_bin(mg.project_id.map(sw)).values
npairs = mg.groupby("study").truth_pair.nunique()
mg["biomes_per_study"] = np.where(mg.study.map(npairs) > 1, "several biomes", "one biome")
ET = {"amplicon": "amplicon", "metabarcoding": "amplicon", "metagenomic": "shotgun metagenomic",
      "assembly": "assembly", "hybrid_assembly": "assembly", "metatranscriptomic": "metatranscriptomic"}
def etype(x):
    s = {ET.get(e, "unknown") for e in (x or ["unknown"])}
    return s.pop() if len(s) == 1 else "mixed"
mg["experiment_type"] = mg.experiment_types.map(etype)
train = pd.read_csv(BUNDLE / "training_set_taxonomy_classifier.tsv", sep="\t", usecols=[0])
train_ids = set(train.iloc[:, 0].astype(str))
mg["in_taxonomy_training_set"] = np.where(mg.sample_id.astype(str).isin(train_ids) | mg.sample_primary_accession.astype(str).isin(train_ids),
                                          "in training set", "not in training set")
print("MGnify reference in taxonomy training set:", (mg.in_taxonomy_training_set == "in training set").mean())
# 71% of this reference trained the taxonomy classifier: score only samples it has not seen (as Supp Fig 5)
mg = mg[mg.in_taxonomy_training_set == "not in training set"].copy()
npairs = mg.groupby("study").truth_pair.nunique()  # recomputed on the samples kept
mg["biomes_per_study"] = np.where(mg.study.map(npairs) > 1, "several biomes", "one biome")
print("MGnify reference:", len(mg), "samples,", mg.study.nunique(), "studies")
rows += breakdown(mg, "MGnify annotations", ["description_length", "biomes_per_study", "experiment_type"])

res = pd.DataFrame(rows)
res.to_csv(OUT / "robustness_breakdown.tsv", sep="\t", index=False, float_format="%.4f")
pd.set_option("display.width", 250)
print(res.round(3).to_string(index=False))

"""Shared inputs and metric code for the bootstrap analysis.

Everything here reproduces the definitions in 02.2_FIGURE_2.ipynb. The functions marked "verbatim" are copied
from the notebook unchanged, apart from formatting. The only new code in this
analysis is the resampling (weights) and the per-sample CAFA aggregation, which
is checked against cafaeval.cafa_eval() in 01_point_estimates.py.

All paths are relative to the repository root.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_fscore_support

# ---------------------------------------------------------------------------
# Hash seed. get_matching_minimal_info_terms() (verbatim from the notebook) returns
# list(matches)[0] over a set of strings; 53 amended lineages match more than one
# pair, so the pair chosen depends on Python's per-process string hashing. We do
# not change the metric; we pin the hash seed so runs are reproducible, and
# 04_hashseed_sensitivity.py reports how much the point estimates move with it.
# ---------------------------------------------------------------------------
PRIMARY_HASH_SEED = "0"


def ensure_hash_seed(seed=PRIMARY_HASH_SEED):
    """Re-execute the current script with PYTHONHASHSEED=seed unless already set."""
    if os.environ.get("PYTHONHASHSEED") != seed:
        env = dict(os.environ, PYTHONHASHSEED=seed)
        os.execve(sys.executable, [sys.executable] + sys.argv, env)


# ---------------------------------------------------------------------------
# Analysis selection: BENCH_ANALYSIS=original (default), four_methods or v115
#   original     : three methods, committed inputs, results in the folder root
#   four_methods : + EXPERT, inputs/results in four_methods/ (built by
#                  scripts/expert/03_build_four_method_inputs.py)
# ---------------------------------------------------------------------------
ANALYSIS = os.environ.get("BENCH_ANALYSIS", "original")
ROOT_OUT = Path("benchmark/expert_bootstrap_2026-12-08")
METADATA_TSV = Path("DATA/BENCHMARK/01.0_unseen_dataset_metadata_and_onn4mst_predictions.tsv")
AMND_ID_MAP = Path("DATA/trapiche_amendments_obo_dict.json")
AMND_OBO = Path("DATA/trapiche_amendments.obo")
STORED_CAFA_ALL = Path("ANALYSIS/CAFA_EVAL_RESULTS/evaluation_all.tsv")

# Methods as used for Figure 2b. ONN4MST = the 0.5-threshold top lineage
# ("0.5 IS USED BECAUSE ITS THE BEST ACCORDING TO CAFA EVAL", notebook cell 51/68).
METHODS = {
    "onn4mst_0.5": "ONN4MST",
    "trapiche_taxo": "Trapiche (taxonomy only)",
    "trapiche_full": "Trapiche (taxonomy + text)",
}
PAIRS = [
    ("trapiche_full", "trapiche_taxo"),
    ("trapiche_taxo", "onn4mst_0.5"),
    ("trapiche_full", "onn4mst_0.5"),
]

if ANALYSIS == "original":
    OUT = ROOT_OUT
    COMPILED_JSON = Path("DATA/BENCHMARK/compiled_trapiche_onn4mst_predictions.json")
    CAFA_GT = Path("DATA/BENCHMARK/OBO_FORMAT_FILES/trapiche_ground_truth_amnd_obo.txt")
    CAFA_PRED_DIR = Path("DATA/BENCHMARK/OBO_FORMAT_FILES/AMND")
elif ANALYSIS in ("four_methods", "v115"):
    # v115: the same four methods, with Trapiche rerun at v1.1.5 (benchmark/v1.1.5_rerun_2026-12-10)
    OUT = ROOT_OUT / "four_methods" if ANALYSIS == "four_methods" else \
        Path("benchmark/v1.1.5_rerun_2026-12-10/analysis")
    COMPILED_JSON = OUT / "inputs" / ("compiled_predictions_with_expert.json" if ANALYSIS == "four_methods"
                                      else "compiled_predictions_v1.1.5.json")
    CAFA_GT = OUT / "inputs" / "OBO_FORMAT_FILES" / "trapiche_ground_truth_amnd_obo.txt"
    CAFA_PRED_DIR = OUT / "inputs" / "OBO_FORMAT_FILES" / "AMND"
    # EXPERT threshold picked like ONN4MST's (best CAFA Fmax); see expert/04_choose_threshold.py
    EXPERT_KEY = os.environ.get("EXPERT_KEY", "expert_0.5")
    METHODS = {"onn4mst_0.5": "ONN4MST", EXPERT_KEY: "EXPERT", **{k: v for k, v in METHODS.items()
                                                               if k != "onn4mst_0.5"}}
    PAIRS = PAIRS + [(f, EXPERT_KEY) for f in ("trapiche_taxo", "trapiche_full")] + \
        [(EXPERT_KEY, "onn4mst_0.5")]
else:
    raise ValueError(f"unknown BENCH_ANALYSIS={ANALYSIS}")
CAFA_FILES = {m: CAFA_PRED_DIR / f"{m}_predictions_amnd_obo.txt" for m in METHODS}

# ---------------------------------------------------------------------------
# Pair-based metric: verbatim notebook logic (cells 43, 44, 38, 45-48, 50, 55)
# ---------------------------------------------------------------------------
ROOTS = [
    'invertebrates', 'non_defined', 'amphibia', 'vertebrates:birds', 'vertebrates:fish',
    'vertebrates:mammals:human', 'vertebrates:mammals:non_human', 'vertebrates:reptile',
    'algae', 'plants', 'echinodermata', 'endosymbionts', 'microbial', 'fungi', 'protists',
    'protozoa', 'porifera', 'engineered', 'air', 'aquatic', 'terrestrial',
]
ENFORCE_LEAFS = ['air', 'echinodermata', 'endosymbionts', 'microbial', 'fungi',
                 'protists', 'protozoa', 'porifera', 'fungi']


def build_keep_terms(amend_id_map):
    """Verbatim from notebook cell 43: the Category:Type pairs."""
    keep_terms = set()
    for r in ROOTS:
        true_root = r.split(":")[-1]
        for key in amend_id_map.keys():
            parts = key.split(":")
            index = parts.index(true_root) if true_root in parts else -1
            if set(ENFORCE_LEAFS).intersection(set(parts)):
                _keep_term = set(ENFORCE_LEAFS).intersection(set(parts))
            elif index == -1:
                continue
            elif len(parts[index:index + 2]) < 2:
                continue
            else:
                _keep_term = parts[index:index + 2]
            keep_terms.add(":".join(_keep_term))
    keep_terms.add("invertebrates:Porifera")
    return keep_terms


def get_matching_minimal_info_terms(term, minimal_info_terms):
    """Verbatim from notebook cell 44: collapse a lineage to a pair / Partial / Other."""
    split_term = set(term.split(":"))
    matches = set()
    partial_matches = set()
    for mit in minimal_info_terms:
        split_mit = set(mit.split(":"))
        if split_mit.issubset(split_term):
            matches.add(mit)
        elif split_term & split_mit:
            partial_matches.add(list(split_term & split_mit)[0])
    if matches:
        return list(matches)[0]
    elif partial_matches:
        return "Partial"
    else:
        return "Other"


def load_pair_data(compiled_json=None, methods=None):
    """Rebuild the pair-metric evaluation table exactly as the notebook does.

    Returns a DataFrame with one row per sample in the evaluation subset:
    sample, study, y_true and one y_pred column per method (capitalised labels,
    as in notebook cell 50).
    """
    d = json.loads(Path(compiled_json or COMPILED_JSON).read_text())
    ground_truth, predictions = d["ground_truth"], d["predictions"]
    amend_id_map = json.loads(AMND_ID_MAP.read_text())
    keep_terms = build_keep_terms(amend_id_map)
    mi = {k: get_matching_minimal_info_terms(k, keep_terms) for k in amend_id_map}

    # cell 38: samples with a non-null prediction from every method and a ground truth
    sets_list = ([set(k for k, v in md.items() if v[0])
                  for method_dict in predictions.values() for md in method_dict.values()]
                 + [set(ground_truth.get(m, {}).keys()) for m in predictions.keys()])
    common = sorted(set.intersection(*sets_list))
    # cells 45-47: drop samples whose ground truth collapses to "Partial"
    mgt = {s: mi[ground_truth["AMND"][s][0]] for s in common}
    samples = sorted(s for s in common if mgt[s] != "Partial")

    meta = pd.read_csv(METADATA_TSV, sep="\t")
    s2study = dict(zip(meta.sample_accession, meta.study_accession))
    df = pd.DataFrame({"sample": samples,
                       "study": [s2study[s] for s in samples],
                       "y_true": [mgt[s].capitalize() for s in samples]})
    for m in (METHODS if methods is None else methods):
        df[m] = [mi[predictions["AMND"][m][s][0]].capitalize() for s in samples]
    return df, common, meta


def _f1(p, r):
    """Notebook's calulate_f1score: F1 from macro P and macro R."""
    if not np.isfinite(p) or not np.isfinite(r) or p + r == 0:
        return 0.0 if (np.isfinite(p) and np.isfinite(r)) else np.nan
    return 2 * p * r / (p + r)


def pair_macro(y_true, y_pred, weights=None):
    """Macro P, R, F1 as in notebook cell 55 (classification_stats, "Macro Avg").

    labels = sorted set of ground-truth labels present (cell 50: true_labels =
    sorted(set(ground_truth_min_info)), passed as labels=). With zero_division=nan a
    label that is never predicted gets precision nan and is left out of the macro
    precision. In a bootstrap replicate, labels are recomputed from the replicate's
    ground truth, so a pair with no samples in that replicate is left out, as the
    main code would do if run on that sample set. `weights` are bootstrap
    multiplicities (equivalent to duplicating rows).
    """
    if weights is not None:
        keep = weights > 0
        y_true, y_pred, weights = y_true[keep], y_pred[keep], weights[keep]
    labels = sorted(set(y_true))
    p, r, _, _ = precision_recall_fscore_support(
        y_true, y_pred, average="macro", labels=labels, zero_division=np.nan,
        sample_weight=weights)
    return p, r, _f1(p, r)


def pair_per_class_f1(y_true, y_pred, labels, weights=None):
    """Per-pair F1 (cell 55 per-class rows) for a fixed label list."""
    _, _, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, zero_division=np.nan, sample_weight=weights)
    f1 = np.asarray(f1, dtype=float)
    f1[np.asarray(support) == 0] = np.nan  # pair absent from this replicate's ground truth
    return f1


# ---------------------------------------------------------------------------
# CAFA metric: per-sample decomposition of cafaeval 1.x
# ---------------------------------------------------------------------------
TAU = np.arange(0.01, 1, 0.01)  # cafa_eval default th_step=0.01


def cafa_per_sample(pred_file, ontologies=None, gt=None):
    """Per-sample precision/recall terms that cafaeval sums.

    Uses cafaeval's own parsers (is_a/part_of, propagation prop='max', orphans
    kept as in cafa_eval's default no_orphans=False). Returns
    ids (n,), has_pred (n, T) bool, prec (n, T), rec (n, T), where
    cafaeval's macro values with norm='cafa' are
      pr(t) = sum_i prec[i,t] / sum_i has_pred[i,t]
      rc(t) = sum_i rec[i,t] / n
    """
    from cafaeval.parser import obo_parser, gt_parser, pred_parser

    if ontologies is None:
        ontologies = obo_parser(str(AMND_OBO), ("is_a", "part_of"), None, True)
        gt = gt_parser(str(CAFA_GT), ontologies)
    pred = pred_parser(str(pred_file), ontologies, gt, "max", None)
    (ns,) = list(pred.keys())
    toi = ontologies[ns].toi
    g = gt[ns].matrix[:, toi]
    p_scores = pred[ns].matrix[:, toi]
    n_gt = g.sum(axis=1)
    n, T = g.shape[0], len(TAU)
    has = np.zeros((n, T), bool)
    prec = np.zeros((n, T))
    rec = np.zeros((n, T))
    for j, tau in enumerate(TAU):
        p = p_scores >= tau
        inter = np.logical_and(p, g).sum(axis=1)
        n_pred = p.sum(axis=1)
        has[:, j] = n_pred > 0
        prec[:, j] = np.divide(inter, n_pred, out=np.zeros(n), where=n_pred > 0)
        rec[:, j] = np.divide(inter, n_gt, out=np.zeros(n), where=n_gt > 0)
    ids = np.empty(n, dtype=object)  # gt.ids is {sample_id: row}
    for sid, i in gt[ns].ids.items():
        ids[i] = sid
    return ids, has, prec, rec, ontologies, gt


def cafa_curve(has, prec, rec, weights=None):
    """Weighted version of cafaeval's macro pr/rc/f curve (norm='cafa')."""
    w = np.ones(has.shape[0]) if weights is None else weights.astype(float)
    n_t = w @ has
    pr = np.divide(w @ prec, n_t, out=np.zeros_like(n_t, dtype=float), where=n_t > 0)
    rc = (w @ rec) / w.sum()
    d = pr + rc
    f = np.divide(2 * pr * rc, d, out=np.zeros_like(d), where=d != 0)
    cov = n_t / w.sum()
    return pr, rc, f, cov


def cafa_fmax(has, prec, rec, weights=None):
    """Fmax and the P, R, tau where it occurs (first maximum, as pandas idxmax).

    cafa_eval drops thresholds with zero coverage before idxmax; those have f = 0
    and cannot be the maximum unless every f is 0.
    """
    pr, rc, f, cov = cafa_curve(has, prec, rec, weights)
    f = np.where(cov > 0, f, -np.inf)
    j = int(np.argmax(f))
    return pr[j], rc[j], f[j], TAU[j]

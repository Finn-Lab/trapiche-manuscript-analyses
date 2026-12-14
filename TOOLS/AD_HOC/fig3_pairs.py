"""Figure 2a biome pairs for Figure 3 (scripts 16 and 19).

Figure 2 collapses each amended-ontology lineage to an Ecosystem Category:Type pair, such as
human:digestive_system or aquatic:marine (common.build_keep_terms / get_matching_minimal_info_terms,
verbatim from 02.2_FIGURE_2.ipynb cells 43-44). Figure 3 scores predictions against these pairs:

  pair_of(lineage)         the lineage's pair (non_defined:digestive_system counted as non_human, MERGE);
                           for a prediction that stops above a pair ("Partial", e.g. host_associated:algae)
                           its deepest Category alone; None if neither
  pair_of(lineage, True)   for a reference: the full pair only, None otherwise (Figure 2 drops these)
  gold_to_amended(term)    GOLD label -> amended lineage, through its deepest mapped ancestor
  pair_pr(truth, pred)     per-sample precision and recall over the pair's terms: matched terms from the
                           Category down (the Type counts only when the Category matches), divided by
                           the predicted terms (0 when there are none) and by the reference terms

get_matching_minimal_info_terms picks list(set)[0] when a lineage matches several pairs, so callers
must run with PYTHONHASHSEED=0, as Figure 2 does (common.ensure_hash_seed).
"""
import functools
import json
import sys
from pathlib import Path

sys.path.insert(0, "benchmark/expert_bootstrap_2026-12-08/scripts")
import common as C  # noqa: E402  (Figure 2 code)

KEEP = C.build_keep_terms(json.loads(C.AMND_ID_MAP.read_text()))
# Figure 3 only: animal digestive systems with no host group (host_associated:animal:digestive_system ->
# non_defined:digestive_system) are counted with the non-human ones, on both sides (decided 2026-12-10).
MERGE = {"non_defined:digestive_system": "non_human:digestive_system"}
CATEGORIES = {k.split(":")[0] for k in KEEP}
_hier = json.loads(Path("DATA/trapiche_ontology_hierarchy.json").read_text())


def norm(t):
    """02.2_FIGURE_2.ipynb normalise_trapiche_term."""
    return t.lower().replace(" ", "_").replace("-", "_")


GOLD2AMND = {norm(k): norm(v) for k, v in _hier["gold"].items()}  # 02.2 cell 14


def gold_to_amended(term):
    """GOLD -> amended lineage. The map covers the terms Trapiche models; for a deeper or unmodelled label,
    map its deepest mapped ancestor and keep the remaining levels (the pair collapse works on tokens)."""
    if not isinstance(term, str) or not term:
        return None
    parts = norm(term).rstrip(")").split(":")
    for i in range(len(parts), 0, -1):
        k = ":".join(parts[:i])
        if k in GOLD2AMND:
            return ":".join([GOLD2AMND[k]] + parts[i:])
    return None


@functools.lru_cache(maxsize=None)
def pair_of(lineage, reference=False):
    if not isinstance(lineage, str) or not lineage:
        return None
    t = norm(lineage)
    m = C.get_matching_minimal_info_terms(t, KEEP)
    if m not in ("Partial", "Other"):
        return MERGE.get(m, m)
    if reference:
        return None
    cats = [x for x in t.split(":") if x in CATEGORIES]
    return cats[-1] if cats else None


def pair_pr(truth, pred):
    t = truth.split(":")
    p = pred.split(":") if isinstance(pred, str) and pred else []
    matched = 0
    for a, b in zip(t, p):
        if a != b:
            break
        matched += 1
    return (matched / len(p) if p else 0.0), matched / len(t)


def pair_label(pair):
    """human:digestive_system -> Human : digestive system (as Figure 2a, with spaces)."""
    if pair is None:
        return None
    return " : ".join(x.replace("non_", "non-").replace("_", " ") for x in pair.split(":")).capitalize()

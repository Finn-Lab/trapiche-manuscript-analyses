#!/usr/bin/env python
"""Nested random subsets of the 6,050-sample benchmark input for the v1.1.5 scaling series (seed 20261210).
Run from the repo root: python benchmark/supp_analyses_2026-12-10/scripts/05_make_scaling_inputs.py"""
import random
src = "benchmark/v1.1.5_rerun_2026-12-10/inputs/unseen_dataset_input_v1.1.5.ndjson"
lines = open(src).read().splitlines()
random.Random(20261210).shuffle(lines)
for n in [1, 500, 1000, 2000, 3000, 4000, 5000, len(lines)]:
    open(f"benchmark/supp_analyses_2026-12-10/scaling/inputs/scaling_n{n:05d}.ndjson", "w").write("\n".join(lines[:n]) + "\n")
    print(n)

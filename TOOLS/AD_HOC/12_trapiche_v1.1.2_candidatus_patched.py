"""Run the trapiche v1.1.2 CLI with the v1.0.4 Krona row parsing restored (diagnostic only).

v1.1.x `extract_taxonomic_edges_from_tsv_row` strips "Candidatus " before converting "_" to " ",
so MGnify labels like g__Candidatus_Obscuribacter become genus "Candidatus". v1.0.4 stripped it
after the underscore conversion. This wrapper patches that one function and calls trapiche.cli.main.
"""
import re
import sys

import trapiche.utils as tu
from trapiche.cli import main


def extract_taxonomic_edges_from_tsv_row(row: str):
    taxonomy_terms = set()
    line = row.replace("Candidatus ", "")
    lineage = [bit for bit in re.split("[\t;]", line) if "__" in bit and not bit.endswith("__")]
    prev = None
    for item in lineage:
        if prev is not None:
            prev1, prev2 = prev.split("__")
            item1, item2 = item.split("__")
            taxonomy_terms.add((
                prev1 + "__" + prev2.split("__")[-1].replace("_", " ").replace("Candidatus ", ""),
                item1 + "__" + item2.split("__")[-1].replace("_", " ").replace("Candidatus ", ""),
            ))
        prev = item
    return taxonomy_terms


tu.extract_taxonomic_edges_from_tsv_row = extract_taxonomic_edges_from_tsv_row
sys.exit(main())

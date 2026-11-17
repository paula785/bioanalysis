"""
Unit tests for the multi-gene full genomic catalog across human chromosomes.
"""

from src.knowledge_base import get_full_gene_examples
from src.utils import validate_dna_sequence


def test_gene_catalog_contains_key_human_loci():
    catalog = get_full_gene_examples()
    expected_genes = {"HBB", "TP53", "BRCA1", "CFTR", "APOE"}
    assert expected_genes.issubset(set(catalog.keys()))


def test_gene_sequences_and_features():
    catalog = get_full_gene_examples()
    for symbol, gene in catalog.items():
        assert gene["symbol"] == symbol
        assert gene["total_len"] == len(gene["sequence"])
        assert gene["total_len"] >= 1000, f"Gene {symbol} sequence should be full locus >= 1000 bp"

        # Check valid DNA
        is_valid, msg, _ = validate_dna_sequence(gene["sequence"])
        assert is_valid, f"Gene {symbol} contains non-canonical DNA: {msg}"

        # Check features
        features = gene["features"]
        assert (
            len(features) >= 4
        ), f"Gene {symbol} should have at least 4 annotated structural features"

        # Check highlight position
        assert 1 <= gene["highlight_pos"] <= gene["total_len"]

"""
GenomeLens - Unit Tests for Open-Source Foundation DNA Transformer
"""

import pytest
from src.models.foundation_transformer import FoundationDNATransformer


def test_foundation_transformer_forward():
    transformer = FoundationDNATransformer()
    seq = "ATGCGTACGTTAGC"
    emb = transformer.get_embeddings(seq)
    assert emb.shape == (512,), f"Expected shape (512,), got {emb.shape}"

    # Test variant delta
    delta = transformer.score_variant_delta("ATGCGTACGTTAGC", "ATGCGAACGTTAGC")
    assert isinstance(delta, float)
    assert 0.0 <= delta <= 2.0

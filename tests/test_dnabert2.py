"""
GenomeLens - Unit Tests for Local DNABERT-2 Model
Module: tests.test_dnabert2
Verifies loading directly from saved_models/dnabert2 and extracting 768-dim embeddings.
"""

from pathlib import Path
import pytest
from src.models.dnabert2 import DNABERT2Transformer, LOCAL_DNABERT_PATH


def test_dnabert2_weights_exist():
    assert LOCAL_DNABERT_PATH.exists()
    assert (LOCAL_DNABERT_PATH / "model.safetensors").exists()
    # Confirm file is ~468 MB
    size_mb = (LOCAL_DNABERT_PATH / "model.safetensors").stat().st_size / (1024 * 1024)
    assert size_mb > 400


def test_dnabert2_inference():
    model = DNABERT2Transformer()
    seq = "ATGCGTACGTTAGC"
    emb = model.get_embeddings(seq)
    assert emb.shape == (768,)

    delta = model.score_variant_delta("ATGCGTACGTTAGC", "ATGCGAACGTTAGC")
    assert isinstance(delta, float)
    assert 0.0 <= delta <= 2.0

"""
GenomeLens - Unit Tests for Module 3 Generative DNA Engine
"""

from src.models.generator import MarkovDNAGenerator, ConvVAE
import torch


def test_markov_generator():
    training_data = [
        "ATGCGATCGATCGATCGATCGATC",
        "ATGCGCGCTATAAAGCGCCGATCGATC",
        "TATAAACGCGATCGATCGATCGATC",
    ]
    gen = MarkovDNAGenerator(order=4)
    gen.fit(training_data)
    assert gen.is_fitted is True

    seq = gen.generate(length=50)
    assert len(seq) == 50
    assert all(b in "ACGT" for b in seq)

    batch = gen.generate_batch(count=3, length=30)
    assert len(batch) == 3
    assert len(batch[0]["sequence"]) == 30
    assert 0.0 <= batch[0]["gc_content"] <= 100.0


def test_conv_vae_shape():
    vae = ConvVAE(seq_len=300, latent_dim=16)
    dummy_x = torch.randn(2, 4, 300)
    recon, mu, logvar = vae(dummy_x)

    assert recon.shape == (2, 4, 300)
    assert mu.shape == (2, 16)
    assert logvar.shape == (2, 16)

"""
GenomeLens - Unit Tests for UI Rich Features, Gene Tracks & Disease Intelligence
"""

import pytest
import plotly.graph_objects as go
from app.components import (
    DISEASE_KNOWLEDGE_BASE,
    HBB_FULL_GENE_SEQUENCE,
    HBB_GENE_FEATURES,
    get_full_gene_examples,
    render_dual_strand_dna,
    render_gene_architecture_track,
)
from src.models.classifier import SequenceClassifierPredictor


def test_hbb_sequence_properties():
    """Validates the canonical 1,605 bp Human HBB gene sequence."""
    assert len(HBB_FULL_GENE_SEQUENCE) == 1605
    # CCAAT box near pos 74
    assert "CCAAT" in HBB_FULL_GENE_SEQUENCE[:100]
    # TATA-like box near pos 122
    assert "CATAAAA" in HBB_FULL_GENE_SEQUENCE[:150]
    # ATG start codon at index 187
    assert HBB_FULL_GENE_SEQUENCE[187:190] == "ATG"
    # Codon 6 GAG (Sickle Cell site at pos 206)
    assert HBB_FULL_GENE_SEQUENCE[205:208] == "GAG"


def test_render_dual_strand_dna():
    """Validates complementary Watson-Crick dual-strand helix generation."""
    seq = "ATGC"
    html = render_dual_strand_dna(seq, max_display=10, start_pos=1)
    assert "5' Strand" in html
    assert "3' Strand" in html
    assert "nuc-a" in html
    assert "nuc-t" in html
    assert "h-bond-2" in html  # A=T double bond
    assert "h-bond-3" in html  # C≡G triple bond
    assert "dna-pair-col" in html


def test_render_gene_architecture_track():
    """Validates Plotly horizontal gene architecture track."""
    fig = render_gene_architecture_track(
        gene_symbol="Human HBB",
        total_len=1605,
        features=HBB_GENE_FEATURES,
        highlight_pos=206,
        highlight_label="Sickle Cell Variant",
    )
    assert isinstance(fig, go.Figure)
    # Check that trace count matches features + backbone + variant pin
    assert len(fig.data) >= len(HBB_GENE_FEATURES) + 1


def test_disease_knowledge_base():
    """Ensures clinical dossiers have all required clinical fields."""
    required_keys = ["sickle_cell", "brca1", "cftr", "mrsa_esbl"]
    for key in required_keys:
        assert key in DISEASE_KNOWLEDGE_BASE
        entry = DISEASE_KNOWLEDGE_BASE[key]
        assert "title" in entry
        assert "gene" in entry
        assert "omim" in entry
        assert "pathophysiology" in entry
        assert "manifestations" in entry
        assert "therapeutics" in entry


def test_sliding_window_scan():
    """Validates sliding window classification across full sequence."""
    predictor = SequenceClassifierPredictor()
    seq = HBB_FULL_GENE_SEQUENCE[:600]
    window_size = 300
    stride = 100

    windows = []
    for start in range(0, len(seq) - window_size + 1, stride):
        subseq = seq[start : start + window_size]
        res = predictor.predict(subseq)
        windows.append(res)

    assert len(windows) == (len(seq) - window_size) // stride + 1
    for w in windows:
        assert "predicted_class" in w
        assert "confidence" in w
        assert 0.0 <= w["confidence"] <= 1.0

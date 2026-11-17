"""
GenomeLens - Unit Tests for JASPAR Transcription Factor Motifs & Sequence Logos
Test file: tests/test_motifs.py
"""

import pytest
from src.motifs import (
    JASPAR_MOTIF_DATABASE,
    compute_information_content,
    match_salient_motifs,
    score_window_against_pwm,
)


def test_jaspar_database_definitions():
    assert "MA0108.2" in JASPAR_MOTIF_DATABASE
    assert "MA0099.3" in JASPAR_MOTIF_DATABASE
    assert "MA0060.1" in JASPAR_MOTIF_DATABASE
    assert "MA0079.5" in JASPAR_MOTIF_DATABASE

    tbp = JASPAR_MOTIF_DATABASE["MA0108.2"]
    assert tbp["tf_name"] == "TBP"
    assert tbp["length"] == 7
    assert len(tbp["matrix"]) == 7


def test_tata_box_pwm_match():
    tbp_matrix = JASPAR_MOTIF_DATABASE["MA0108.2"]["matrix"]

    # Canonical TATA-box sequence
    log_odds, pct = score_window_against_pwm("TATAAAA", tbp_matrix)
    assert pct >= 90.0
    assert log_odds > 5.0

    # Non-promoter random GC sequence
    _, low_pct = score_window_against_pwm("GCGCGCG", tbp_matrix)
    assert low_pct < 40.0


def test_ap1_enhancer_pwm_match():
    ap1_matrix = JASPAR_MOTIF_DATABASE["MA0099.3"]["matrix"]
    log_odds, pct = score_window_against_pwm("TGAGTCA", ap1_matrix)
    assert pct >= 90.0
    assert log_odds > 5.0


def test_information_content_bits():
    tbp_matrix = JASPAR_MOTIF_DATABASE["MA0108.2"]["matrix"]
    logo_data = compute_information_content(tbp_matrix)

    assert len(logo_data) == 7
    for col in logo_data:
        assert "A" in col and "C" in col and "G" in col and "T" in col
        assert "total_bits" in col
        assert 0.0 <= col["total_bits"] <= 2.0

    # Pos 2 is highly conserved A (90% A) -> total bits should be > 1.0
    assert logo_data[1]["total_bits"] > 1.0


def test_match_salient_motifs_enrichment():
    # Sequence containing TATA-box at pos 20..27
    seq = "CCACTGGTTGAGTCACCCATCTCTGACTCATGAGGTTCAAGTGAGTCACTTGGAAGTAGGTCATGGGCGGGGCCTGGCAACTGAGTCAGACACTTGAGGTCAGGAGTTCGAGACCAGCCTGGCCAACATGGTGAAACCCTGTCTCTACTAAAAATACAAAAATTAGCTGGGCGTGGTGGCACGCGCCTGTAATCCCAGCTACTCGGGAGGCTGAGGCAGGAGAATCGCTTGAACCCAGGAGGCGGAGGTTGCAGTGAGCCGAGATCGCGCCACTGCACTCCAGCCTGGGCGACAGAGCGAGACTCCGTCTCAAAAAA"

    # Mock salient windows
    windows = [
        {"start": 10, "end": 17, "motif_sequence": "TGAGTCA", "mean_importance": 0.88},
    ]

    enriched = match_salient_motifs(seq, windows, min_pct=70.0)
    assert len(enriched) == 1
    assert "jaspar_match" in enriched[0]
    match = enriched[0]["jaspar_match"]
    assert match["tf_name"] == "FOS::JUN (AP-1)"
    assert match["jaspar_id"] == "MA0099.3"
    assert len(match["logo_data"]) == 7

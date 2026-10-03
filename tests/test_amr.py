"""
GenomeLens - Unit Tests for Module 4 AMR Detector
"""

from src.models.amr_matcher import AntibioticResistanceDetector


def test_amr_positive_match():
    detector = AntibioticResistanceDetector()
    if not detector.references:
        return

    # Use first 150 bp of blaTEM-1 reference
    ref_gene = detector.references[0]
    test_subseq = "TTTTTT" + ref_gene["sequence"][:150] + "AAAAAA"

    hits = detector.scan_sequence(test_subseq, k=15, min_identity=60.0)
    assert len(hits) > 0
    top_hit = hits[0]
    assert top_hit["gene_symbol"] == ref_gene["gene_symbol"]
    assert top_hit["identity_pct"] >= 60.0
    assert "Beta-lactam" in top_hit["drug_class"]


def test_amr_negative_control():
    detector = AntibioticResistanceDetector()
    # Random non-resistance sequence
    random_seq = "ATGC" * 25  # 100 bp repetitive
    hits = detector.scan_sequence(random_seq, k=15, min_identity=80.0)
    assert len(hits) == 0

"""
GenomeLens - Unit Tests for Module 4 AMR Detector
"""

from src.models.amr_matcher import AntibioticResistanceDetector


def test_amr_positive_match(matcher):
    detector = matcher

    # Use first 150 bp of blaTEM-1 reference
    ref_gene = detector.references[0]
    test_subseq = "TTTTTT" + ref_gene["sequence"][:150] + "AAAAAA"

    hits = detector.scan_sequence(test_subseq, k=15, min_identity=60.0)
    assert len(hits) > 0
    top_hit = hits[0]
    assert top_hit["gene_symbol"] == ref_gene["gene_symbol"]
    assert top_hit["identity_pct"] >= 60.0
    assert top_hit["match_type"] == "fragment"
    assert top_hit["reference_coverage_pct"] < 80


def test_amr_negative_control(matcher):
    detector = matcher
    # Random non-resistance sequence
    random_seq = "ATGC" * 25  # 100 bp repetitive
    hits = detector.scan_sequence(random_seq, k=15, min_identity=80.0)
    assert len(hits) == 0


def test_full_gene_identity_and_reverse_coordinates(matcher, amr_reference):
    from src.utils import get_reverse_complement

    ref = amr_reference["sequence"]
    query = "AAAAA" + get_reverse_complement(ref) + "TTTTTTTTT"
    hits = matcher.scan_sequence(query)
    hit = next(h for h in hits if h["strand"] == "-")
    assert hit["identity_pct"] == 100
    assert hit["reference_coverage_pct"] == 100
    assert hit["match_type"] == "gene"
    assert (hit["match_start"], hit["match_end"]) == (6, len(ref) + 5)
    assert hit["query_coverage_pct"] == round(100 * len(ref) / len(query), 2)


def test_identity_counts_matches_not_alignment_score(matcher, amr_reference):
    ref = amr_reference["sequence"]
    alternate = "A" if ref[100] != "A" else "C"
    query = ref[:100] + alternate + ref[101:]
    hit = matcher.scan_sequence(query, check_reverse_strand=False)[0]
    assert hit["aligned_length"] == len(ref)
    assert hit["identity_pct"] == round(100 * (len(ref) - 1) / len(ref), 1)
    assert hit["reference_coverage_pct"] == 100


def test_short_exact_fragment_is_not_a_gene(matcher, amr_reference):
    query = amr_reference["sequence"][20:70]
    hit = matcher.scan_sequence(query, check_reverse_strand=False)[0]
    assert hit["identity_pct"] == 100
    assert hit["match_type"] == "fragment"
    assert hit["reference_coverage_pct"] == round(100 * 50 / 240, 2)


def test_alignment_gaps_are_included_in_identity_denominator(matcher, amr_reference):
    ref = amr_reference["sequence"]
    query = ref[:100] + "N" + ref[100:]
    hit = matcher.scan_sequence(query, check_reverse_strand=False)[0]
    assert hit["aligned_length"] == len(ref) + 1
    assert hit["identity_pct"] == round(100 * len(ref) / (len(ref) + 1), 1)
    assert hit["reference_coverage_pct"] == 100

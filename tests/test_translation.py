"""
GenomeLens - Unit Tests for Central Dogma, Codon Translation & Grantham Consequence
Test file: tests/test_translation.py
"""

import pytest
from src.translation import (
    CODON_TABLE,
    get_blosum62_score,
    get_grantham_distance,
    predict_codon_consequence,
    translate_codon,
    translate_sequence,
)
from src.models.mutation_predictor import MutationEffectPredictor


def test_standard_genetic_code():
    assert translate_codon("ATG") == "M"
    assert translate_codon("GAG") == "E"
    assert translate_codon("GTG") == "V"
    assert translate_codon("TAA") == "*"
    assert translate_codon("TAG") == "*"
    assert translate_codon("TGA") == "*"
    assert translate_codon("TTT") == "F"
    assert translate_codon("XYZ") == "?"


def test_translate_sequence():
    dna = "ATGGTGCACCTGACTCCTGAGGAG"
    aa = translate_sequence(dna, frame=1)
    assert aa == "MVHLTPEE"

    # Frame 2 translation
    aa_f2 = translate_sequence(dna, frame=2)
    assert len(aa_f2) == 7


def test_grantham_distance_matrix():
    # Glu to Val (Sickle Cell)
    dist_ev, cat_ev = get_grantham_distance("E", "V")
    assert dist_ev == 121
    assert cat_ev == "Moderately Radical"

    # Cys to Gly (BRCA1 Cys61Gly)
    dist_cg, cat_cg = get_grantham_distance("C", "G")
    assert dist_cg == 159
    assert cat_cg == "Radical"

    # Leu to Ile (Conservative aliphatic)
    dist_li, cat_li = get_grantham_distance("L", "I")
    assert dist_li == 5
    assert cat_li == "Conservative"

    # Identical
    dist_ee, cat_ee = get_grantham_distance("E", "E")
    assert dist_ee == 0
    assert "Identical" in cat_ee


def test_blosum62_substitution():
    assert get_blosum62_score("E", "E") == 5
    assert get_blosum62_score("C", "C") == 9
    assert get_blosum62_score("E", "V") == -2
    assert get_blosum62_score("C", "G") == -3


def test_sickle_cell_missense_consequence():
    # Human HBB Exon 1 coding region:
    # Codon 1: ATG (Met)
    # Codon 2: GTG (Val)
    # Codon 3: CAC (His)
    # Codon 4: CTG (Leu)
    # Codon 5: ACT (Thr)
    # Codon 6: CCT (Pro)
    # Codon 7: GAG (Glu) -> wait, in HBB CDS:
    # ATG(1) GTG(2) CAC(3) CTG(4) ACT(5) CCT(6) GAG(7) GAG(8)...
    # In historical notation without Met, Glu6Val is codon 7 of CDS.
    # If seq starts at ATG: pos 20 is the 2nd base of codon 7 (GAG): pos 19=G, 20=A, 21=G.
    seq = "ATGGTGCACCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAAC"
    res = predict_codon_consequence(seq, position_1based=20, alt_base="T", cds_start=1)

    assert res["variant_type"] == "Missense"
    assert res["codon_ref"] == "GAG"
    assert res["codon_mut"] == "GTG"
    assert res["aa_ref"] == "E"
    assert res["aa_mut"] == "V"
    assert res["grantham_score"] == 121
    assert "p.Glu7Val" in res["hgvs_protein"] or "p.Glu" in res["hgvs_protein"]
    assert res["blosum62_score"] == -2


def test_synonymous_silent_consequence():
    seq = "ATGGTGCACCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAAC"
    # Position 21 is G in GAG (codon 7). If mutated to A, codon becomes GAA (also Glu!)
    res = predict_codon_consequence(seq, position_1based=21, alt_base="A", cds_start=1)

    assert res["variant_type"] == "Synonymous (Silent)"
    assert res["codon_ref"] == "GAG"
    assert res["codon_mut"] == "GAA"
    assert res["aa_ref"] == "E"
    assert res["aa_mut"] == "E"
    assert res["grantham_score"] == 0


def test_nonsense_stop_gained_consequence():
    seq = "ATGGTGCACCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAAC"
    # Codon 9: AAG (Lys) at positions 25..27. Position 25 is A. If mutated to T -> TAG (Stop Ter!)
    res = predict_codon_consequence(seq, position_1based=25, alt_base="T", cds_start=1)

    assert res["variant_type"] == "Nonsense (Stop-Gained)"
    assert res["codon_ref"] == "AAG"
    assert res["codon_mut"] == "TAG"
    assert res["aa_mut"] == "*"
    assert "Ter" in res["hgvs_protein"]


def test_mutation_predictor_with_codon_info():
    predictor = MutationEffectPredictor()
    seq = "ATGGTGCACCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAAC"
    res = predictor.predict_mutation(
        seq, position_1based=20, alternate_base="T", cds_start=1, sequence_context="coding"
    )

    assert "codon_info" in res
    assert res["codon_info"]["variant_type"] == "Missense"
    assert res["codon_info"]["grantham_score"] == 121
    assert res["pathogenicity_score"] > 0.0

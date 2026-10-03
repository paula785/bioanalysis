"""
GenomeLens - Unit Tests for Module 2 Mutation Predictor
"""

import pytest
from src.models.mutation_predictor import MutationEffectPredictor, SiameseMutationCNN


def test_mutation_identical():
    predictor = MutationEffectPredictor()
    seq = "ATGCGATCGATCGATC"
    res = predictor.predict_mutation(seq, position_1based=1, alternate_base="A")
    assert res["is_harmful"] is False
    assert "No Mutation" in res["verdict"]


def test_mutation_snv():
    predictor = MutationEffectPredictor()
    seq = "ATGCGATCGATCGATC" * 5  # 80 bp
    # Mutate position 10 ('C' -> 'T')
    res = predictor.predict_mutation(seq, position_1based=10, alternate_base="T")

    assert res["position"] == 10
    assert res["alternate_base"] == "T"
    assert 0.0 <= res["pathogenicity_score"] <= 1.0
    assert "verdict" in res
    assert "flanking_window_wt" in res


def test_mutation_out_of_bounds():
    predictor = MutationEffectPredictor()
    seq = "ATGC"
    with pytest.raises(ValueError):
        predictor.predict_mutation(seq, position_1based=10, alternate_base="A")

"""
GenomeLens - Unit Tests for Module 1 Classifier
"""

import numpy as np
import torch
from src.models.classifier import DNASequenceCNN, SequenceClassifierPredictor, CLASS_NAMES


def test_classifier_forward():
    model = DNASequenceCNN(num_classes=4)
    # Batch size 2, 4 channels, 300 bp
    dummy_input = torch.randn(2, 4, 300)
    logits = model(dummy_input)
    assert logits.shape == (2, 4)


def test_predictor_predict():
    predictor = SequenceClassifierPredictor()
    seq = "ATGCGATCGATCGATCGATC" * 10  # 200 bp
    result = predictor.predict(seq)

    assert "predicted_class" in result
    assert result["predicted_class"] in CLASS_NAMES
    assert 0.0 <= result["confidence"] <= 1.0
    assert len(result["probabilities"]) == 4


def test_saliency_computation():
    predictor = SequenceClassifierPredictor()
    seq = "TATAAAGCGCCGATCGATC" * 5  # 95 bp
    saliency, top_motifs = predictor.compute_saliency(seq)

    assert len(saliency) == len(seq)
    assert np.all(saliency >= 0.0)
    assert np.all(saliency <= 1.0)
    assert len(top_motifs) > 0

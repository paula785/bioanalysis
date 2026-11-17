"""
GenomeLens - Quality Gate Tests: Model Weights & Metric Validation
"""

import json
from pathlib import Path
import pytest

from src.models.classifier import SequenceClassifierPredictor, DEFAULT_CLASSIFIER_WEIGHTS
from src.models.mutation_predictor import MutationEffectPredictor, DEFAULT_MUTATION_WEIGHTS
from src.models.generator import MarkovDNAGenerator, DEFAULT_MARKOV_PATH

SAVED_MODELS_DIR = Path(__file__).resolve().parent.parent / "saved_models"
METRICS_PATH = SAVED_MODELS_DIR / "metrics.json"


def test_weights_exist_on_disk():
    """Ensures real trained weight files are present."""
    assert DEFAULT_CLASSIFIER_WEIGHTS.exists(), "Classifier baseline weights missing!"
    assert DEFAULT_MUTATION_WEIGHTS.exists(), "Mutation Siamese weights missing!"
    assert DEFAULT_MARKOV_PATH.exists(), "Markov promoter transitions missing!"
    assert METRICS_PATH.exists(), "Metrics documentation missing!"


def test_metrics_json_integrity():
    """Verifies that metrics.json contains documented evaluation results."""
    data = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    assert "module1_classifier" in data
    assert "module2_mutation" in data

    m1 = data["module1_classifier"]
    assert m1["accuracy"] >= 0.70
    assert m1["per_class"]["promoter"]["f1_score"] >= 0.85

    m2 = data["module2_mutation"]
    assert m2["auroc"] >= 0.60
    assert m2["training_pairs"] >= 500


def test_classifier_loads_trained_weights():
    """Verifies SequenceClassifierPredictor initializes with trained weights."""
    pred = SequenceClassifierPredictor()
    assert pred.has_trained_weights is True
    card = pred.model_card()
    assert card["has_trained_weights"] is True
    assert card["license"] == "MIT (Open Source)"


def test_mutation_loads_trained_weights():
    """Verifies MutationEffectPredictor initializes with trained weights."""
    pred = MutationEffectPredictor()
    assert pred.has_trained_weights is True
    card = pred.model_card()
    assert card["has_trained_weights"] is True


def test_markov_loads_trained_transitions():
    """Verifies MarkovDNAGenerator initializes with learned promoter transitions."""
    gen = MarkovDNAGenerator()
    assert gen.is_fitted is True
    assert len(gen.start_kmers) > 100
    assert len(gen.transitions) > 500


def test_nucleotide_transformer_local_weights():
    """Verifies Nucleotide Transformer v2 (50M) local weights exist in saved_models."""
    nt_dir = SAVED_MODELS_DIR / "nucleotide_transformer"
    assert nt_dir.exists(), "saved_models/nucleotide_transformer missing!"
    assert (
        nt_dir / "model.safetensors"
    ).exists(), "Nucleotide Transformer model.safetensors missing!"
    size_mb = (nt_dir / "model.safetensors").stat().st_size / (1024 * 1024)
    assert size_mb >= 200, f"Expected >= 200MB, got {size_mb:.1f}MB"


def test_dnabert2_local_weights():
    """Verifies DNABERT-2-117M (Apache-2.0) local weights exist in saved_models."""
    dnabert_dir = SAVED_MODELS_DIR / "dnabert2"
    assert dnabert_dir.exists(), "saved_models/dnabert2 missing!"
    assert (dnabert_dir / "model.safetensors").exists(), "DNABERT-2 model.safetensors missing!"
    size_mb = (dnabert_dir / "model.safetensors").stat().st_size / (1024 * 1024)
    assert size_mb >= 400, f"Expected >= 400MB, got {size_mb:.1f}MB"

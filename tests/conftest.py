"""Offline service fixtures; real weights are an explicit integration suite."""

import random
import pytest
import numpy as np
import torch
from fastapi.testclient import TestClient
from server.application import create_app
from server.registry import ModelRegistry
from src.models.mutation_predictor import MutationEffectPredictor
from src.models.amr_matcher import AntibioticResistanceDetector


def pytest_addoption(parser):
    parser.addoption(
        "--run-models",
        action="store_true",
        help="Include real local model inference and asset checks",
    )


def pytest_collection_modifyitems(config, items):
    entire = {"test_model_quality.py", "test_foundation.py", "test_dnabert2.py", "test_mutation.py"}
    named = {
        "test_predictor_predict",
        "test_saliency_computation",
        "test_sliding_window_scan",
        "test_mutation_predictor_with_codon_info",
    }
    for item in items:
        if item.path.name in entire or item.name in named:
            item.add_marker(pytest.mark.model_integration)
        if item.get_closest_marker("model_integration") and not config.getoption("--run-models"):
            item.add_marker(pytest.mark.skip(reason="Use --run-models with prepared local assets"))


class FixtureClassifier:
    has_trained_weights = True

    def predict(self, sequence):
        return {
            "predicted_class": "promoter",
            "confidence": 0.7,
            "probabilities": {"promoter": 0.7, "enhancer": 0.1, "splice_site": 0.1, "other": 0.1},
            "sequence_length": len(sequence),
        }

    def compute_saliency(self, sequence, target_class=None):
        return np.linspace(0, 1, len(sequence)), []


class ConstantMutationNetwork(torch.nn.Module):
    def forward(self, reference, alternate):
        return torch.full((reference.shape[0], 1), 0.5)


class FixtureGenerator:
    is_fitted = True
    order = 5
    transitions = {"TATAA": {"A": 1}}

    def generate(self, length, seed=None):
        return ((seed or "ACGTA") + "ACGT" * length)[:length]


class FixtureFoundation:
    model_name = "nucleotide-transformer test fixture"

    def get_embeddings(self, sequence):
        return np.ones(512)

    def score_variant_delta(self, reference, alternate):
        return 0.0 if reference == alternate else 0.05


@pytest.fixture
def mutation_model():
    # Exercise the actual mutation/consequence logic with an explicit constant
    # test network. No production asset, training, or network is involved.
    model = MutationEffectPredictor.__new__(MutationEffectPredictor)
    model.has_trained_weights = True
    model.device = torch.device("cpu")
    model.model = ConstantMutationNetwork().eval()
    return model


@pytest.fixture
def amr_reference():
    sequence = "".join(random.Random(12).choices("ACGT", k=240))
    return {
        "id": "fixture_ref",
        "gene_symbol": "fixture-AMR",
        "drug_class": "Fixture drug class",
        "mechanism": "Test alignment",
        "organism": "Synthetic test reference",
        "sequence": sequence,
    }


@pytest.fixture
def matcher(tmp_path, amr_reference):
    detector = AntibioticResistanceDetector(str(tmp_path / "missing.json"))
    detector.references = [amr_reference]
    return detector


@pytest.fixture
def registry(tmp_path, mutation_model, matcher):
    result = ModelRegistry(root=tmp_path)
    result.models.update(
        classifier=FixtureClassifier(),
        mutation=mutation_model,
        generator=FixtureGenerator(),
        amr=matcher,
        foundation=FixtureFoundation(),
    )
    return result


@pytest.fixture
def client(registry):
    with TestClient(
        create_app(registry, initialize_models=False), raise_server_exceptions=False
    ) as instance:
        yield instance

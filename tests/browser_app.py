"""Explicit offline browser-test server. Never used by the production launcher."""

from pathlib import Path
import torch
from server.application import create_app
from server.registry import ModelRegistry
from src.models.mutation_predictor import MutationEffectPredictor
from src.models.amr_matcher import AntibioticResistanceDetector
from src.knowledge_base import get_preset_examples
from tests.conftest import (
    FixtureClassifier,
    ConstantMutationNetwork,
    FixtureGenerator,
    FixtureFoundation,
)

registry = ModelRegistry(root=Path("__browser_test_no_assets__"))
mutation = MutationEffectPredictor.__new__(MutationEffectPredictor)
mutation.has_trained_weights = True
mutation.device = torch.device("cpu")
mutation.model = ConstantMutationNetwork().eval()
amr = AntibioticResistanceDetector(db_path="__browser_test_no_references__.json")
preset = next(p for p in get_preset_examples().values() if p["module"] == "resistance")
amr.references = [
    {
        "id": "fixture_ref",
        "gene_symbol": "fixture-AMR",
        "drug_class": "Fixture reference class",
        "mechanism": "Synthetic browser-test fixture",
        "organism": "Fixture",
        "sequence": preset["sequence"],
    }
]
registry.models.update(
    classifier=FixtureClassifier(),
    mutation=mutation,
    generator=FixtureGenerator(),
    amr=amr,
    foundation=FixtureFoundation(),
)
app = create_app(registry, initialize_models=False)


@app.middleware("http")
async def mark_fixture(request, call_next):
    response = await call_next(request)
    response.headers["X-GenomeLens-Test-Fixture"] = "true"
    return response

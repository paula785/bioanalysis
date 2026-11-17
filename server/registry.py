"""Application-scoped models with independent failures and serialized access."""

import logging
from contextlib import ExitStack, contextmanager
from threading import BoundedSemaphore, RLock

from server.config import ROOT, LIMITS
from server.errors import ApiError

log = logging.getLogger("genomelens")
ASSETS = {
    "classifier": "saved_models/classifier_baseline.pt",
    "mutation": "saved_models/mutation_siamese.pt",
    "generator": "saved_models/markov_promoters.json",
    "amr": "data/processed/amr_reference_core.json",
    "foundation": "saved_models/nucleotide_transformer/model.safetensors",
    "dnabert2": "saved_models/dnabert2/model.safetensors",
}


def load_model(name, root):
    if name == "classifier":
        from src.models.classifier import SequenceClassifierPredictor

        return SequenceClassifierPredictor(weights_path=str(root / ASSETS[name]))
    if name == "mutation":
        from src.models.mutation_predictor import MutationEffectPredictor

        return MutationEffectPredictor(weights_path=str(root / ASSETS[name]))
    if name == "generator":
        from src.models.generator import MarkovDNAGenerator

        return MarkovDNAGenerator(model_path=str(root / ASSETS[name]))
    if name == "amr":
        from src.models.amr_matcher import AntibioticResistanceDetector

        return AntibioticResistanceDetector(db_path=str(root / ASSETS[name]))
    if name == "foundation":
        from src.models.foundation_transformer import FoundationDNATransformer

        return FoundationDNATransformer()
    from src.models.dnabert2 import DNABERT2Transformer

    return DNABERT2Transformer()


class ModelRegistry:
    def __init__(self, root=ROOT, loader=load_model):
        self.root = root
        self.loader = loader
        self.models = {}
        self.failures = {}
        self.locks = {name: RLock() for name in ASSETS}
        self.slots = BoundedSemaphore(LIMITS["concurrent_analyses"])

    def get(self, name):
        with self.locks[name]:
            if name in self.models:
                return self.models[name]
            if name in self.failures or not (self.root / ASSETS[name]).is_file():
                raise ApiError(
                    "model_unavailable",
                    f"{name.title()} unavailable. Run python scripts/assets.py validate and prepare the documented assets.",
                    503,
                )
            try:
                model = self.loader(name, self.root)
                ready = getattr(model, "has_trained_weights", getattr(model, "is_fitted", True))
                if not ready or (name == "amr" and not model.references):
                    raise ValueError("Asset has no trained parameters or reference records")
                self.models[name] = model
                return model
            except Exception as exc:
                self.failures[name] = type(exc).__name__
                log.warning("model_load_failed model=%s error_type=%s", name, type(exc).__name__)
                raise ApiError(
                    "model_unavailable",
                    f"{name.title()} failed to load. Validate its assets and dependencies, then restart the local server.",
                    503,
                ) from exc

    def initialize_baselines(self):
        for name in ("classifier", "mutation", "generator", "amr"):
            try:
                self.get(name)
            except ApiError:
                pass

    def readiness(self):
        return {
            name: {
                "state": (
                    "ready"
                    if name in self.models
                    else (
                        "unavailable"
                        if name in self.failures or not (self.root / path).is_file()
                        else "not_loaded"
                    )
                ),
                "asset_present": (self.root / path).is_file(),
                "message": (
                    "Loaded locally"
                    if name in self.models
                    else (
                        "Not loaded; availability is confirmed on first use"
                        if (self.root / path).is_file() and name not in self.failures
                        else "Run the asset validation command"
                    )
                ),
            }
            for name, path in ASSETS.items()
        }

    @contextmanager
    def analysis(self, *names):
        locks = [self.locks[name] for name in sorted(set(names))]
        if not self.slots.acquire(blocking=False):
            raise ApiError(
                "analysis_busy", "Two analyses are already running. Wait briefly, then retry.", 429
            )
        try:
            with ExitStack() as stack:
                for lock in locks:
                    stack.enter_context(lock)
                yield
        finally:
            self.slots.release()

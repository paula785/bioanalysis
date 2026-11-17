"""
Unit tests verifying the expanded preset catalog and all benchmark sequences.
"""

from src.knowledge_base import get_preset_examples
from src.utils import validate_dna_sequence


def test_presets_count_and_categories():
    presets = get_preset_examples()
    assert len(presets) >= 20, f"Expected at least 20 presets, found {len(presets)}"

    modules = set(p["module"] for p in presets.values())
    assert {"classifier", "mutation", "generative", "resistance"}.issubset(modules)


def test_preset_sequences_are_valid_dna():
    presets = get_preset_examples()
    for name, p in presets.items():
        if "sequence" in p:
            is_valid, msg, _ = validate_dna_sequence(p["sequence"])
            assert is_valid, f"Preset '{name}' sequence contains non-canonical nucleotides: {msg}"
            assert len(p["sequence"]) >= 50, f"Preset '{name}' is too short: {len(p['sequence'])}"


def test_mutation_presets_coordinates():
    presets = get_preset_examples()
    for name, p in presets.items():
        if p["module"] == "mutation":
            assert "position" in p, f"Mutation preset '{name}' missing position"
            assert "ref_base" in p, f"Mutation preset '{name}' missing ref_base"
            assert "alt_base" in p, f"Mutation preset '{name}' missing alt_base"
            assert 1 <= p["position"] <= len(p["sequence"])
            # Ensure ref base matches position in sequence
            actual_ref = p["sequence"][p["position"] - 1]
            assert (
                actual_ref == p["ref_base"]
            ), f"Mismatch in {name}: expected {p['ref_base']}, found {actual_ref}"

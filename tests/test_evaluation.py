import json

import pytest

from scripts.evaluate_models import load_dataset


def test_evaluation_detects_reverse_complement_overlap_between_splits(tmp_path):
    dataset = tmp_path / "classifier.json"
    dataset.write_text(
        json.dumps(
            {
                "provenance": {
                    "source": "Test fixture for the human-data schema",
                    "version": "fixture",
                    "license": "test",
                    "label_definition": "test",
                    "population": "human",
                },
                "samples": [
                    {
                        "id": "first",
                        "group": "a",
                        "split": "train",
                        "label": "other",
                        "request": {"sequence": "ACG" * 10},
                    },
                    {
                        "id": "second",
                        "group": "b",
                        "split": "test",
                        "label": "other",
                        "request": {"sequence": "CGT" * 10},
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="across splits"):
        load_dataset(dataset, "classifier")

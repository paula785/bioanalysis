"""Evaluate the served classifier or human variant comparison on a local labeled set."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from pydantic import ValidationError
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    classification_report,
    confusion_matrix,
    roc_auc_score,
)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.assets import sha256
from server.config import ROOT, VERSION
from server.errors import ApiError
from server.registry import ASSETS, ModelRegistry
from server.schemas import ClassifyRequest, MutationRequest
from server.services import AnalysisService
from src.utils import get_reverse_complement

CLASSES = ("promoter", "enhancer", "splice_site", "other")


def load_dataset(path, task):
    dataset = json.loads(path.read_text(encoding="utf-8"))
    provenance = dataset["provenance"]
    for field in ("source", "version", "license", "label_definition", "population"):
        if not isinstance(provenance.get(field), str) or not provenance[field].strip():
            raise ValueError(f"Provide dataset provenance field {field!r}.")
    if provenance["population"].lower() != "human":
        raise ValueError("This benchmark is scoped to human data.")

    ids, groups, sequences = set(), {}, {}
    samples = dataset["samples"]
    labels = CLASSES if task == "classifier" else ("benign", "pathogenic")
    input_key = "sequence" if task == "classifier" else "reference_sequence"
    for row in samples:
        identifier, group, split = row["id"], row["group"], row["split"]
        if not all(isinstance(value, str) and value.strip() for value in (identifier, group)):
            raise ValueError("Every sample needs a nonempty ID and related-example group.")
        if identifier in ids:
            raise ValueError(f"Repeated sample ID: {identifier}.")
        ids.add(identifier)
        if split not in ("train", "validation", "test") or row["label"] not in labels:
            raise ValueError(f"Invalid split or label for sample {identifier}.")
        sequence = "".join(row["request"][input_key].split()).upper()
        canonical = min(sequence, get_reverse_complement(sequence))
        if (
            groups.setdefault(group, split) != split
            or sequences.setdefault(canonical, split) != split
        ):
            raise ValueError(f"Group or exact sequence appears across splits: {identifier}.")

    held_out = [row for row in samples if row["split"] == "test"]
    if not held_out:
        raise ValueError("Include a held-out test split.")
    return provenance, samples, held_out


def ranking_metrics(rows):
    targets = [row["label"] == "pathogenic" for row in rows]
    if len(set(targets)) < 2:
        return {"count": len(rows), "auroc": None, "average_precision": None}
    scores = [row["score"] for row in rows]
    return {
        "count": len(rows),
        "auroc": roc_auc_score(targets, scores),
        "average_precision": average_precision_score(targets, scores),
        "constant_score_average_precision": sum(targets) / len(targets),
    }


def evaluate(path, task, service):
    provenance, samples, held_out = load_dataset(path, task)
    scored, unavailable = [], []
    for row in held_out:
        try:
            if task == "classifier":
                request = ClassifyRequest.model_validate(
                    {**row["request"], "compute_saliency": False}
                )
                output = service.classify(request)
                prediction = {"prediction": output["predicted_class"]}
            else:
                request = MutationRequest.model_validate(row["request"])
                output = service.mutation(request)
                if output["raw_model_score"] is None:
                    unavailable.append({"id": row["id"], "reason": "identical_bases"})
                    continue
                prediction = {
                    "score": output["comparison_score"],
                    "raw_model_score": output["raw_model_score"],
                    "method": output["score_method"],
                }
            scored.append({"id": row["id"], "label": row["label"], **prediction})
        except ValidationError:
            unavailable.append({"id": row["id"], "reason": "invalid_request"})
        except ApiError as exc:
            if exc.status_code not in (400, 422):
                raise
            unavailable.append({"id": row["id"], "reason": exc.code})

    if task == "classifier":
        truth = [row["label"] for row in scored]
        predicted = [row["prediction"] for row in scored]
        train_labels = Counter(row["label"] for row in samples if row["split"] == "train")
        majority = train_labels.most_common(1)[0][0] if train_labels else None
        metrics = {
            "accuracy": accuracy_score(truth, predicted) if scored else None,
            "class_order": CLASSES,
            "confusion_matrix": confusion_matrix(truth, predicted, labels=CLASSES).tolist(),
            "per_class": classification_report(
                truth, predicted, labels=CLASSES, output_dict=True, zero_division=0
            ),
            "training_majority_baseline_accuracy": (
                accuracy_score(truth, [majority] * len(truth)) if majority and scored else None
            ),
        }
    else:
        metrics = {
            "comparison_score": ranking_metrics(scored),
            "raw_model_score": ranking_metrics(
                [{**row, "score": row["raw_model_score"]} for row in scored]
            ),
            "by_scoring_method": {
                method: ranking_metrics([row for row in scored if row["method"] == method])
                for method in sorted({row["method"] for row in scored})
            },
        }

    return {
        "app_version": VERSION,
        "task": task,
        "dataset": provenance,
        "dataset_sha256": sha256(path),
        "split_counts": Counter(row["split"] for row in samples),
        "test_count": len(held_out),
        "coverage": len(scored) / len(held_out),
        "metrics": metrics,
        "predictions": scored,
        "unavailable": unavailable,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=("classifier", "mutation"))
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.dataset.resolve() == args.output.resolve():
        parser.error("Choose an output path different from the dataset.")
    try:
        report = evaluate(args.dataset, args.task, AnalysisService(ModelRegistry()))
        report["model_sha256"] = sha256(ROOT / ASSETS[args.task])
    except (ApiError, OSError, KeyError, TypeError, ValueError) as exc:
        parser.exit(1, f"Evaluation failed: {exc}\n")
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, allow_nan=False)
        output.write("\n")
    print(f"Saved held-out results to {args.output}. Coverage: {report['coverage']:.1%}")


if __name__ == "__main__":
    main()

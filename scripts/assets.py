"""Offline validation and explicit preparation of local inference assets."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "asset-manifest.json"
SPECS = {
    "classifier": {
        "files": ["saved_models/classifier_baseline.pt"],
        "provenance": "Local CNN on synthetic motif-inserted sequences",
        "prepare": "python scripts/train_classifier.py",
    },
    "mutation": {
        "files": ["saved_models/mutation_siamese.pt"],
        "provenance": "Local Siamese CNN on synthetic motif-disruption pairs, not ClinVar",
        "prepare": "python scripts/train_mutation.py",
    },
    "generator": {
        "files": ["saved_models/markov_promoters.json"],
        "provenance": "Local Markov fit; 500 synthetic sequences plus two seed examples",
        "prepare": "python scripts/train_generator.py",
    },
    "amr": {
        "files": ["data/processed/amr_reference_core.json"],
        "provenance": "Ten source-defined public-domain AMR reference genes (NCBI AMRFinderPlus / CARD)",
        "prepare": "python scripts/download_data.py",
    },
    "hyenadna_promoter": {
        "folder": "hyenadna_promoter",
        "repo": "ArunBt64/hyenadna-tiny-nontata-promoters",
        "revision": "main",
        "license": "Apache-2.0",
        "files": [
            f"saved_models/hyenadna_promoter/{n}"
            for n in (
                "model.safetensors",
                "config.json",
                "configuration_hyena.py",
                "modeling_hyena.py",
                "tokenization_hyena.py",
                "tokenizer_config.json",
                "special_tokens_map.json",
            )
        ],
        "provenance": "Open-source pretrained HyenaDNA fine-tuned on Genomic Benchmarks human non-TATA promoters",
        "prepare": "Bundled in repository (<2 MB)",
    },
    "hyenadna_enhancer": {
        "folder": "hyenadna_enhancer",
        "repo": "Rocketknight1/hyenadna-tiny-1k-seqlen-hf-finetuned-human-enhancers",
        "revision": "main",
        "license": "Apache-2.0",
        "files": [
            f"saved_models/hyenadna_enhancer/{n}"
            for n in (
                "model.safetensors",
                "config.json",
                "configuration_hyena.py",
                "modeling_hyena.py",
                "tokenization_hyena.py",
                "tokenizer_config.json",
                "special_tokens_map.json",
            )
        ],
        "provenance": "Open-source pretrained HyenaDNA fine-tuned on Genomic Benchmarks human Cohn enhancers",
        "prepare": "Bundled in repository (<1 MB)",
    },
    "dnabert2": {
        "folder": "dnabert2",
        "repo": "zhihan1996/DNABERT-2-117M",
        "revision": "7bce263b15377fc15361f52cfab88f8b586abda0",
        "license": "Apache-2.0",
        "files": [
            f"saved_models/dnabert2/{n}"
            for n in (
                "model.safetensors",
                "config.json",
                "tokenizer.json",
                "tokenizer_config.json",
                "special_tokens_map.json",
                "configuration_bert.py",
                "bert_layers.py",
                "bert_padding.py",
                "flash_attn_triton.py",
            )
        ],
        "provenance": "Pretrained provider model, locally converted safetensors container",
        "prepare": "python scripts/assets.py download dnabert2",
    },
    "foundation": {
        "folder": "nucleotide_transformer",
        "repo": "InstaDeepAI/nucleotide-transformer-v2-50m-multi-species",
        "revision": "81b29e5786726d891dbf929404ef20adca5b36f1",
        "license": "CC BY-NC-SA 4.0",
        "files": [
            f"saved_models/nucleotide_transformer/{n}"
            for n in (
                "model.safetensors",
                "config.json",
                "vocab.txt",
                "tokenizer_config.json",
                "special_tokens_map.json",
                "esm_config.py",
                "modeling_esm.py",
            )
        ],
        "provenance": "Pretrained provider model; downstream biological validity not established",
        "prepare": "python scripts/assets.py download foundation",
    },
}


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def record():
    assets = {}
    for name, spec in SPECS.items():
        files = []
        for relative in spec["files"]:
            path = ROOT / relative
            files.append(
                {
                    "path": relative,
                    "sha256": sha256(path) if path.is_file() else None,
                    "bytes": path.stat().st_size if path.is_file() else None,
                }
            )
        assets[name] = {**spec, "files": files}
    MANIFEST.write_text(
        json.dumps(
            {
                "version": "3.1.0",
                "description": "Reviewed file fingerprints identify assets; they do not establish biological provenance or model accuracy.",
                "assets": assets,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print("Recorded asset-manifest.json. Review its diff before distribution.")


def validate(strict=False):
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    failed = False
    for name, spec in manifest["assets"].items():
        missing, mismatched = [], []
        for file in spec["files"]:
            path = ROOT / file["path"]
            if not path.is_file():
                missing.append(file["path"])
            elif not file["sha256"] or sha256(path) != file["sha256"]:
                mismatched.append(file["path"])
        print(
            f"[{'MISMATCH' if mismatched else 'MISSING' if missing else 'OK'}] {name}: {spec['provenance']}"
        )
        for relative in missing + mismatched:
            print(f"    {relative}")
        if missing:
            print(f"    Preparation: {spec['prepare']}")
        failed |= bool(mismatched or (strict and missing))
    print("Validation is offline. Missing assets disable only their associated tools.")
    if failed:
        raise SystemExit(1)


def prepare_cached_code():
    cache = Path.home() / ".cache/huggingface/modules/transformers_modules"
    for name in ("dnabert2", "foundation"):
        spec = SPECS[name]
        for relative in spec["files"]:
            target = ROOT / relative
            source = cache / spec["repo"] / spec["revision"] / target.name
            if target.suffix == ".py" and not target.exists() and source.is_file():
                shutil.copyfile(source, target)
                print(f"Prepared pinned cached source: {relative}")


def download(name):
    from huggingface_hub import snapshot_download

    spec = SPECS[name]
    folder = ROOT / "saved_models" / spec["folder"]
    patterns = ["*.json", "*.py", "*.txt", "LICENSE*", "README.md"]
    if not (folder / "model.safetensors").exists():
        patterns += ["*.safetensors", "pytorch_model.bin"]
    print(f"Downloading {spec['repo']} at {spec['revision']}. License: {spec['license']}")
    expected = json.loads(MANIFEST.read_text(encoding="utf-8"))["assets"][name]["files"]
    folder.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=f"{name}-download-", dir=folder.parent) as temporary:
        staged = Path(temporary)
        snapshot_download(
            repo_id=spec["repo"],
            revision=spec["revision"],
            local_dir=str(staged),
            allow_patterns=patterns,
        )
        if (
            not (folder / "model.safetensors").exists()
            and not (staged / "model.safetensors").exists()
            and (staged / "pytorch_model.bin").exists()
        ):
            import torch
            from safetensors.torch import save_file

            state = torch.load(staged / "pytorch_model.bin", map_location="cpu", weights_only=True)
            save_file(
                {key: tensor.contiguous().clone() for key, tensor in state.items()},
                str(staged / "model.safetensors"),
            )
        verified = []
        for item in expected:
            destination = ROOT / item["path"]
            candidate = staged / destination.name
            source = candidate if candidate.is_file() else destination
            if not source.is_file() or sha256(source) != item["sha256"]:
                raise SystemExit(
                    f"Missing or mismatched reviewed asset: {item['path']}. "
                    "The installed files were preserved."
                )
            if source == candidate:
                verified.append((candidate, destination))
        folder.mkdir(exist_ok=True)
        for candidate, destination in verified:
            candidate.replace(destination)
    print("Installed assets match the reviewed manifest.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("validate", help="Offline existence and fingerprint checks")
    check.add_argument("--strict", action="store_true", help="Also fail on missing optional assets")
    commands.add_parser("record", help="Explicitly record current file hashes")
    commands.add_parser(
        "prepare-cached-code", help="Copy pinned model source already cached locally"
    )
    get = commands.add_parser(
        "download", help="Explicit network download of a pinned optional model"
    )
    get.add_argument("name", choices=["dnabert2", "foundation"])
    args = parser.parse_args()
    if args.command == "validate":
        validate(args.strict)
    elif args.command == "record":
        record()
    elif args.command == "prepare-cached-code":
        prepare_cached_code()
    else:
        download(args.name)


if __name__ == "__main__":
    main()

"""Capabilities, reference illustrations, and truthful model cards."""

import json
from fastapi import APIRouter, Request
from server.config import ROOT, VERSION, LIMITS
from server.errors import ApiError
from server.schemas import (
    GeneCatalogResponse,
    GeneDetail,
    GenomeArchitectureInfoResponse,
    ReadinessResponse,
    ExamplesResponse,
    ModelCardResponse,
)
from src.knowledge_base import (
    DISEASE_KNOWLEDGE_BASE,
    HBB_FULL_GENE_SEQUENCE,
    HBB_GENE_FEATURES,
    get_full_gene_examples,
    get_preset_examples,
)

router = APIRouter(prefix="/api", tags=["Metadata"])


@router.get("/health")
def health(request: Request):
    registry = request.app.state.registry
    states = registry.readiness()
    return {
        "status": "operational",
        "version": VERSION,
        "engine": "Local research inference",
        "models": {
            "classifier_trained": states["classifier"]["state"] == "ready",
            "mutation_trained": states["mutation"]["state"] == "ready",
            "generator_fitted": states["generator"]["state"] == "ready",
            "amr_references": (
                len(registry.models["amr"].references) if "amr" in registry.models else 0
            ),
        },
    }


@router.get("/readiness", response_model=ReadinessResponse)
def readiness(request: Request):
    return {
        "version": VERSION,
        "capabilities": request.app.state.registry.readiness(),
        "limits": LIMITS,
        "vcf_scoring": "No verified genomic/transcript mappings installed; import and inspection available",
        "coordinate_system": "1-based inclusive",
        "external_services": "Only queried on explicit resolver, structure, or AI chat requests",
    }


@router.get("/examples", response_model=ExamplesResponse)
def examples():
    presets = get_preset_examples()
    for item in presets.values():
        item["provenance"] = (
            "Illustrative local example; sequence identity and annotation provenance require independent verification"
        )
    return {
        "presets": presets,
        "genes": get_full_gene_examples(),
        "hbb_full_gene": {
            "symbol": "HBB",
            "sequence": HBB_FULL_GENE_SEQUENCE,
            "total_len": len(HBB_FULL_GENE_SEQUENCE),
            "features": HBB_GENE_FEATURES,
        },
    }


@router.get("/model-card", response_model=ModelCardResponse)
def model_card():
    path = ROOT / "saved_models/metrics.json"
    try:
        metrics = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except (ValueError, OSError):
        metrics = {}
    held_out = {}
    for key, filename in (
        ("classifier", "artifacts/classifier-evaluation.json"),
        ("mutation", "artifacts/mutation-evaluation.json"),
        ("generator", "artifacts/generator-evaluation.json"),
        ("amr", "artifacts/amr-evaluation.json"),
    ):
        eval_path = ROOT / filename
        if eval_path.exists():
            try:
                report = json.loads(eval_path.read_text(encoding="utf-8"))
                held_out[key] = (
                    {
                        "test_count": report.get("test_count"),
                        "coverage": report.get("coverage"),
                        "dataset_sha256": report.get("dataset_sha256"),
                        "model_sha256": report.get("model_sha256"),
                        "metrics": report.get("metrics"),
                    }
                    if "metrics" in report
                    else report
                )
            except (ValueError, OSError):
                pass
    if held_out:
        metrics["held_out_evaluation"] = held_out
    warnings = [
        "Baseline CNN/Markov weights use synthetic training data; Module 1 integrates open-source pretrained HyenaDNA (promoter/enhancer) and JASPAR 2024 / vertebrate splice PWMs.",
        "Mutation training metrics evaluate the raw CNN; the served heuristic combines CNN, k-mer, and optional coding rules.",
    ]
    if held_out:
        warnings.append(
            "Local 4-module held-out benchmark reports are attached under metrics.held_out_evaluation; see docs/evaluation.md for sample counts and limitations."
        )
    return {
        "platform_name": "GenomeLens",
        "version": VERSION,
        "license": "MIT source code; model assets have separate licenses",
        "datasets": {
            "module1_promoters": "Ensemble: 1D-CNN (1,280 train / 320 test synthetic) + open-source pretrained HyenaDNA (Genomic Benchmarks human_nontata_promoters & human_enhancers_cohn) + JASPAR 2024 & vertebrate splice PWMs",
            "module2_variants": "Synthetic motif-disruption pairs (640 train / 160 test) + optional Nucleotide Transformer v2 (EsmForMaskedLM) & DNABERT-2 zero-shot representation delta",
            "module3_generative": "500 synthetic promoter-grammar examples plus two local seed examples",
            "module4_amr": "Ten source-defined public-domain AMR reference genes (NCBI AMRFinderPlus / CARD)",
            "gene_catalog": "Illustrative sequence and feature catalog; not a verified reference genome",
            "held_out_local_human_benchmark": "4-module benchmark constructed from curated knowledge_base, resolver, and AMR reference loci (scripts/build_human_benchmarks.py)",
        },
        "pretrained_foundation_models": {
            "dnabert2": {
                "name": "DNABERT-2-117M",
                "embedding_dim": 768,
                "license": "Apache-2.0",
                "revision": "7bce263b15377fc15361f52cfab88f8b586abda0",
            },
            "nucleotide_transformer": {
                "name": "Nucleotide Transformer v2 (50M)",
                "embedding_dim": 512,
                "license": "CC BY-NC-SA 4.0",
            },
        },
        "metrics": metrics,
        "warnings": warnings,
    }


@router.get("/diseases")
def diseases():
    return DISEASE_KNOWLEDGE_BASE


@router.get("/genes", response_model=GeneCatalogResponse)
def genes():
    return {"genes": list(get_full_gene_examples().values())}


@router.get("/genes/{symbol}", response_model=GeneDetail)
def gene(symbol: str):
    result = get_full_gene_examples().get(symbol.upper())
    if not result:
        raise ApiError("unknown_gene", "Gene not in the illustrative catalog.", 404)
    return result


@router.get("/genome/info", response_model=GenomeArchitectureInfoResponse)
def genome_info():
    return {
        "reference_build": "GRCh38 (educational overview, no reference assembly bundled)",
        "total_haploid_bases": 3099750718,
        "total_chromosomes": 24,
        "total_protein_coding_genes": 19969,
        "mean_gc_content": 40.9,
        "exome_percentage": 1.5,
        "explanation": "Genome-scale summary for education. The five illustrative loci do not provide whole-genome annotation or reference mapping.",
    }

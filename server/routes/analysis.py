"""Typed REST adapters; biological behavior lives in AnalysisService."""

from fastapi import APIRouter, Request
from server import schemas as s
from server.services import AnalysisService
from server.config import LIMITS
from server.errors import ApiError, dna
from src.utils import validate_dna_sequence, calculate_gc_content
from src.vcf_parser import evaluate_vcf_batch

router = APIRouter(prefix="/api", tags=["Analysis"])


def service(request):
    return AnalysisService(request.app.state.registry)


@router.post("/validate", response_model=s.SequenceValidationResponse)
def validate(req: s.ValidateRequest):
    seq = "".join(req.sequence.split()).upper()
    valid, message, indices = validate_dna_sequence(seq)
    eligible, analysis_message = None, None
    if req.operation:
        try:
            dna(seq, LIMITS[req.operation])
            eligible = True
        except ApiError as exc:
            eligible, analysis_message = False, exc.detail
    return {
        "is_valid": valid,
        "message": ("Review invalid bases; positions are 1-based." if indices else message)
        or "Valid DNA; N represents an unknown base.",
        "bad_indices": [i + 1 for i in indices],
        "length": len(seq),
        "gc_content": calculate_gc_content(seq),
        "analysis_eligible": eligible,
        "analysis_message": analysis_message,
    }


@router.post("/classify", response_model=s.ClassifyResponse)
def classify(req: s.ClassifyRequest, request: Request):
    return service(request).classify(req)


@router.post("/scan", response_model=s.ScanResponse)
def scan(req: s.ScanRequest, request: Request):
    return service(request).scan(req)


@router.post("/mutation", response_model=s.MutationResponse)
def mutation(req: s.MutationRequest, request: Request):
    return service(request).mutation(req)


@router.post("/generate", response_model=s.GenerateResponse)
def generate(req: s.GenerateRequest, request: Request):
    return service(request).generate(req)


@router.post("/amr", response_model=s.AmrResponse)
def amr(req: s.AmrRequest, request: Request):
    return service(request).amr(req)


@router.post("/vcf/batch", response_model=s.VcfBatchResponse)
def vcf(req: s.VcfBatchRequest, request: Request):
    with request.app.state.registry.analysis():
        result = evaluate_vcf_batch(req.vcf_text)
    if not result["total_variants"]:
        raise ApiError(
            "empty_vcf", "No variant records found. Include at least one eight-column VCF record."
        )
    return result


@router.post("/foundation/embed", response_model=s.FoundationEmbedResponse)
def foundation_embed(req: s.FoundationEmbedRequest, request: Request):
    return service(request).foundation("foundation", req)


@router.post("/foundation/delta", response_model=s.FoundationDeltaResponse)
def foundation_delta(req: s.FoundationDeltaRequest, request: Request):
    return service(request).foundation("foundation", req, True)


@router.post("/dnabert2/embed", response_model=s.FoundationEmbedResponse)
def dnabert_embed(req: s.FoundationEmbedRequest, request: Request):
    return service(request).foundation("dnabert2", req)


@router.post("/dnabert2/delta", response_model=s.FoundationDeltaResponse)
def dnabert_delta(req: s.FoundationDeltaRequest, request: Request):
    return service(request).foundation("dnabert2", req, True)

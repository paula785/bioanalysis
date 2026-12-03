"""
GenomeLens - Pydantic Schemas for FastAPI Endpoints
Module: server.schemas
"""

from typing import Any, Dict, List, Optional, Literal
from pydantic import BaseModel, Field


class EvidenceResponse(BaseModel):
    warnings: List[str] = Field(default_factory=list)
    model_version: str = "3.1.0"
    provenance: str = "Local research prototype; independent biological validation pending"


class ErrorResponse(BaseModel):
    code: str
    message: str
    detail: str
    request_id: str
    fields: Optional[Any] = None


class ValidateRequest(BaseModel):
    sequence: str = Field(..., max_length=100000)
    operation: Optional[Literal["classify", "mutation", "amr"]] = None


class CapabilityInfo(BaseModel):
    state: Literal["ready", "not_loaded", "unavailable"]
    asset_present: bool
    message: str


class ReadinessResponse(BaseModel):
    version: str
    capabilities: Dict[str, CapabilityInfo]
    limits: Dict[str, int]
    vcf_scoring: str
    coordinate_system: str
    external_services: str


class Preset(BaseModel):
    module: str
    category: str = "Examples"
    description: str = ""
    sequence: str = ""
    position: Optional[int] = None
    ref_base: Optional[str] = None
    alt_base: Optional[str] = None
    provenance: str = "Illustrative example"


class ExamplesResponse(BaseModel):
    presets: Dict[str, Preset]
    genes: Dict[str, Any]
    hbb_full_gene: Dict[str, Any]


class ModelCardResponse(BaseModel):
    platform_name: str
    version: str
    license: str
    datasets: Dict[str, str]
    pretrained_foundation_models: Dict[str, Dict[str, Any]]
    metrics: Dict[str, Any]
    warnings: List[str]


class SequenceValidationResponse(BaseModel):
    is_valid: bool
    message: str
    length: int
    gc_content: float
    bad_indices: List[int] = Field(default_factory=list)
    analysis_eligible: Optional[bool] = None
    analysis_message: Optional[str] = None


class ClassifyRequest(BaseModel):
    sequence: str = Field(
        ...,
        max_length=100000,
        description="DNA sequence string (A, C, G, T, N); maximum 5,000 normalized bases",
    )
    compute_saliency: bool = Field(
        True, description="Whether to compute Input*Grad saliency attributions"
    )


class ClassifyResponse(EvidenceResponse):
    predicted_class: str
    confidence: float
    probabilities: Dict[str, float]
    sequence_length: int
    gc_content: float
    saliency_scores: Optional[List[float]] = None
    top_motifs: Optional[List[Dict[str, Any]]] = None
    interpretation: str


class ScanRequest(BaseModel):
    sequence: str = Field(
        ..., max_length=100000, description="Up to 50,000 normalized bases and 1,000 windows"
    )
    window_size: int = Field(300, ge=100, le=600, description="Window size in base pairs")
    stride: int = Field(50, ge=10, le=200, description="Stride step size in base pairs")


class WindowPrediction(BaseModel):
    window_idx: int
    start_bp: int
    center_bp: int
    end_bp: int
    predicted_class: str
    confidence: float
    promoter_prob: float
    enhancer_prob: float
    splice_prob: float
    other_prob: float


class ScanResponse(EvidenceResponse):
    total_length: int
    window_size: int
    stride: int
    total_windows: int
    windows: List[WindowPrediction]


class MutationRequest(BaseModel):
    reference_sequence: str = Field(
        ...,
        max_length=100000,
        description="Wild-type reference DNA sequence; up to 5,000 normalized bases",
    )
    position: int = Field(..., ge=1, description="1-based mutation position")
    alternate_base: str = Field(
        ..., min_length=1, max_length=1, description="Alternate mutated base (A, C, G, or T)"
    )
    use_foundation: bool = Field(
        False, description="Whether to also score variant delta with Nucleotide Transformer"
    )
    cds_start: int = Field(1, ge=1, description="1-based start index of coding frame (default 1)")
    sequence_context: Literal["unspecified", "coding"] = "unspecified"


class MutationResponse(EvidenceResponse):
    position: int
    reference_base: str
    alternate_base: str
    pathogenicity_score: float = Field(deprecated=True, description="Alias for comparison_score.")
    comparison_score: float
    score_method: str
    raw_model_score: Optional[float] = None
    verdict: str
    is_harmful: Optional[bool] = Field(
        deprecated=True, description="Unavailable for changed variants."
    )
    delta_gc: float
    original_gc: float
    mutated_gc: float
    kmer_perturbation: float
    flanking_window_wt: str
    flanking_window_mut: str
    interpretation: str
    foundation_delta: Optional[float] = None
    codon_info: Optional[Dict[str, Any]] = None
    scored_window_start: int = 1
    scored_window_end: int = 300


class StructureResponse(BaseModel):
    uniprot_id: str
    alphafold_id: str
    pdb_url: str
    gene_symbol: str
    title: str
    highlight_residue: Optional[int] = None
    highlight_label: Optional[str] = None


class ResolveVariantRequest(BaseModel):
    identifier: str = Field(
        ..., min_length=1, max_length=200, description="Variant rsID (e.g. rs334) or HGVS notation"
    )


class ResolveVariantResponse(EvidenceResponse):
    is_resolved: bool
    source: str
    rsid: Optional[str] = None
    hgvs_c: Optional[str] = None
    hgvs_p: Optional[str] = None
    gene_symbol: Optional[str] = None
    disease_name: Optional[str] = None
    clinical_significance: Optional[str] = None
    gnomad_maf: Optional[float] = None
    gnomad_label: Optional[str] = None
    ref_base: Optional[str] = None
    alt_base: Optional[str] = None
    target_position_in_seq: Optional[int] = None
    flanking_sequence: Optional[str] = None
    message: Optional[str] = None
    supports_snv: bool = False
    cds_start: Optional[int] = None
    chromosome: Optional[str] = None
    coordinate: Optional[int] = None


class GenerateRequest(BaseModel):
    count: int = Field(5, ge=1, le=20, description="Number of synthetic sequences to generate")
    length: int = Field(300, ge=100, le=500, description="Target sequence length in base pairs")
    seed_kmer: Optional[str] = Field(
        None, max_length=5, description="Optional 5-mer seed (e.g. TATAA)"
    )


class SyntheticSequenceRecord(BaseModel):
    id: str
    sequence: str
    length: int
    gc_content: float
    promoter_fidelity_pct: Optional[float] = None
    predicted_class: Optional[str] = None


class GenerateResponse(EvidenceResponse):
    sequences: List[SyntheticSequenceRecord]
    mean_gc_content: float
    generator_order: int
    model_type: str


class AmrRequest(BaseModel):
    sequence: str = Field(
        ...,
        min_length=20,
        max_length=100000,
        description="Bacterial DNA contig; up to 20,000 normalized bases",
    )
    min_identity: float = Field(
        70.0, ge=50.0, le=100.0, description="Minimum alignment identity threshold %"
    )
    check_reverse_strand: bool = Field(True, description="Scan both strands")


class AmrHit(BaseModel):
    gene_id: str
    gene_symbol: str
    drug_class: str
    mechanism: str
    identity_pct: float
    match_start: int
    match_end: int
    strand: str
    organism: str
    aligned_length: int
    reference_coverage_pct: float
    query_coverage_pct: float
    match_type: Literal["gene", "fragment"]


class AmrResponse(EvidenceResponse):
    total_hits: int
    hits: List[AmrHit]
    targeted_drug_classes: List[str]
    top_identity_pct: float
    interpretation: str
    fragments: List[AmrHit] = Field(default_factory=list)
    coordinate_system: str = "1-based inclusive, original input sequence"


class FoundationEmbedRequest(BaseModel):
    sequence: str = Field(..., min_length=6, max_length=1000, description="DNA sequence to embed")


class FoundationEmbedResponse(EvidenceResponse):
    model_name: str
    embedding_dim: int
    mean_activation: float
    l2_norm: float
    sample_values: List[float]


class FoundationDeltaRequest(BaseModel):
    ref_sequence: str = Field(
        ..., min_length=6, max_length=1000, description="Reference wild-type sequence"
    )
    mut_sequence: str = Field(..., min_length=6, max_length=1000, description="Mutated sequence")


class FoundationDeltaResponse(EvidenceResponse):
    model_name: str
    cosine_delta: float
    interpretation: str


# ==============================================================================
# VCF Batch & Whole Human Genome Schemas
# ==============================================================================
class VcfBatchRequest(BaseModel):
    vcf_text: str = Field(
        ..., max_length=2097152, description="VCF text; 1,000 records / 2 MiB maximum"
    )


class VcfVariantResult(BaseModel):
    status: Literal["scored", "unsupported", "invalid"]
    reason: str
    line_number: int
    variant_id: str
    chromosome: str
    position: Optional[int] = None
    gene_symbol: Optional[str] = None
    ref_allele: str
    alt_allele: str
    raw_line: str
    info_text: str
    format: Optional[str] = None
    samples: List[str] = Field(default_factory=list)
    verdict: Optional[str] = None
    pathogenicity_score: Optional[float] = None
    confidence: Optional[float] = None
    comparison_score: Optional[float] = None
    score_method: Optional[str] = None
    mutation_type: Optional[str] = None
    hgvs_c: Optional[str] = None
    hgvs_p: Optional[str] = None
    wt_amino_acid: Optional[str] = None
    mut_amino_acid: Optional[str] = None
    grantham_distance: Optional[int] = None
    grantham_class: Optional[str] = None
    blosum62_score: Optional[int] = None
    uniprot_id: Optional[str] = None
    disease_title: Optional[str] = None
    pdb_url: Optional[str] = None
    database_annotation: Optional[str] = None
    transcript_id: Optional[str] = None


class VcfBatchResponse(EvidenceResponse):
    total_variants: int
    pathogenic_count: int
    benign_count: int
    vus_count: int
    variants: List[VcfVariantResult]
    header_lines: List[str] = Field(default_factory=list)
    scored_count: int
    unsupported_count: int
    invalid_count: int


class GeneFeature(BaseModel):
    name: str
    type: str
    start: int
    end: int
    color: str
    desc: str


class GeneDetail(BaseModel):
    provenance: str = "Illustrative catalog sequence and features; not a verified reference mapping"
    symbol: str
    name: str
    organism: str
    chromosome: str
    coordinates: str
    total_len: int
    sequence: str
    features: List[GeneFeature]
    disease_key: str
    highlight_pos: int
    highlight_label: str


class GeneCatalogResponse(BaseModel):
    genes: List[GeneDetail]


class GenomeArchitectureInfoResponse(BaseModel):
    reference_build: str
    total_haploid_bases: int
    total_chromosomes: int
    total_protein_coding_genes: int
    mean_gc_content: float
    exome_percentage: float
    explanation: str


# ==============================================================================
# AI Research Assistant & RAG Schemas
# ==============================================================================
class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=4000)


class ChatContext(BaseModel):
    route: Optional[str] = Field(None, max_length=120)
    active_module: Optional[str] = Field(None, max_length=40)
    draft_summary: Optional[str] = Field(None, max_length=1500)
    result_summary: Optional[str] = Field(None, max_length=2500)
    explorer_summary: Optional[str] = Field(None, max_length=1500)
    sequence_preview: Optional[str] = Field(None, max_length=400)


class ChatRequest(BaseModel):
    messages: List[ChatMessage] = Field(..., min_length=1, max_length=24)
    include_context: bool = True
    context: Optional[ChatContext] = None


class ChatCitation(BaseModel):
    id: str
    title: str
    category: str
    source: str
    snippet: str
    score: float


class ChatResponse(EvidenceResponse):
    reply: str
    model: str
    citations: List[ChatCitation] = Field(default_factory=list)
    used_context: bool = False


class ChatStatusResponse(BaseModel):
    configured: bool
    provider: str
    model: str
    rag_documents: int
    message: str

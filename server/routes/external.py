from fastapi import APIRouter
from fastapi.responses import Response
from server.schemas import ResolveVariantRequest, ResolveVariantResponse, StructureResponse
from server.external import fetch_structure, uniprot_id
from src.knowledge_base import DISEASE_KNOWLEDGE_BASE
from src.resolver import resolve_variant_identifier

router = APIRouter(prefix="/api", tags=["External records"])


@router.post("/resolve/variant", response_model=ResolveVariantResponse)
def resolve(req: ResolveVariantRequest):
    return resolve_variant_identifier(req.identifier)


@router.get("/structure/pdb/{accession}")
def structure_file(accession: str):
    return Response(fetch_structure(accession), media_type="chemical/x-pdb")


@router.get("/structure/{accession}", response_model=StructureResponse)
def structure(accession: str):
    value = uniprot_id(accession)
    record = next((v for v in DISEASE_KNOWLEDGE_BASE.values() if v.get("uniprot_id") == value), {})
    return {
        "uniprot_id": value,
        "alphafold_id": f"AF-{value}-F1",
        "pdb_url": f"/api/structure/pdb/{value}",
        "gene_symbol": record.get("gene", value),
        "title": record.get("title", f"AlphaFold {value}"),
        "highlight_residue": record.get("highlight_residue"),
        "highlight_label": record.get("highlight_label"),
    }

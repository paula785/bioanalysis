"""Conservative VCF inspection; never guess genomic coordinates or alleles."""

import re
from typing import Any, Dict, List, Optional

VCF_MAX_BYTES = 2 * 1024 * 1024
VCF_MAX_RECORDS = 1000
_BASES = re.compile(r"[ACGTN]+", re.IGNORECASE)
_SYMBOLIC = re.compile(r"<[^\s<>,]+>")
_BREAKEND = re.compile(
    r"(?i:[ACGTN]+)(?P<right>[\[\]])[^\s\[\],]+:[0-9]+(?P=right)"
    r"|(?P<left>[\[\]])[^\s\[\],]+:[0-9]+(?P=left)(?i:[ACGTN]+)"
    r"|\.(?i:[ACGTN]+)|(?i:[ACGTN]+)\."
)


def valid_alt(text: str) -> bool:
    if text == ".":
        return True
    return all(
        allele == "*"
        or _BASES.fullmatch(allele)
        or _SYMBOLIC.fullmatch(allele)
        or _BREAKEND.fullmatch(allele)
        for allele in text.split(",")
    )


def parse_vcf_header(vcf_lines: List[str]) -> Dict[str, Any]:
    metadata = {"fileformat": "VCFv4.2", "infos": [], "filters": []}
    for line in vcf_lines:
        if line.startswith("##fileformat="):
            metadata["fileformat"] = line.split("=", 1)[1]
        elif line.startswith("##reference="):
            metadata["reference"] = line.split("=", 1)[1]
    return metadata


def parse_vcf_record(line: str) -> Optional[Dict[str, Any]]:
    line = line.rstrip("\r\n")
    if not line.strip() or line.lstrip("\ufeff \t").startswith("#"):
        return None
    parts = line.split("\t")
    count = len(parts)
    parts += [""] * max(0, 8 - count)
    info = dict(
        item.split("=", 1) if "=" in item else (item, "true")
        for item in parts[7].split(";")
        if item and item != "."
    )
    try:
        position = int(parts[1]) if re.fullmatch(r"[0-9]+", parts[1]) else None
    except ValueError:
        position = None
    error = None
    if count < 8:
        error = "A VCF record requires at least eight tab-separated columns."
    elif any(field == "" for field in parts):
        error = "A VCF column is empty. Use a dot for a missing value."
    elif position is None or position < 1:
        error = "POS must be a positive integer."
    elif not _BASES.fullmatch(parts[3]):
        error = "REF must contain nucleotide bases."
    elif not valid_alt(parts[4]):
        error = "ALT contains an invalid allele."
    return {
        "chrom": parts[0],
        "pos": position,
        "id": parts[2] or ".",
        "ref": parts[3],
        "alt": parts[4],
        "qual": parts[5],
        "filter": parts[6],
        "info": info,
        "info_text": parts[7],
        "format": parts[8] if count > 8 else None,
        "samples": parts[9:],
        "raw_line": line,
        "error": error,
    }


def parse_vcf_text(vcf_text: str) -> List[Dict[str, Any]]:
    if len(vcf_text.encode("utf-8")) > VCF_MAX_BYTES:
        raise ValueError("VCF exceeds 2 MiB.")
    records = []
    for number, line in enumerate(vcf_text.split("\n"), 1):
        record = parse_vcf_record(line)
        if record is not None:
            record["line_number"] = number
            records.append(record)
            if len(records) > VCF_MAX_RECORDS:
                raise ValueError("VCF exceeds 1,000 records.")
    return records


def evaluate_vcf_batch(
    vcf_text: str, mutation_predictor=None, verified_mappings=None
) -> Dict[str, Any]:
    """Mappings are deployment-owned, exact assembly/allele/transcript records.

    None are bundled: illustrative catalog sequences are not verified references.
    Caller-supplied VCF annotations never authorize scoring or override a score.
    """
    records = parse_vcf_text(vcf_text)
    header_lines = [line for line in vcf_text.lstrip("\ufeff").splitlines() if line.startswith("#")]
    metadata = parse_vcf_header(header_lines)
    results = []
    for rec in records:
        row = {
            "variant_id": rec["id"],
            "chromosome": rec["chrom"],
            "position": rec["pos"],
            "ref_allele": rec["ref"],
            "alt_allele": rec["alt"],
            "line_number": rec["line_number"],
            "raw_line": rec["raw_line"],
            "info_text": rec["info_text"],
            "format": rec["format"],
            "samples": rec["samples"],
            "gene_symbol": rec["info"].get("GENE"),
            "database_annotation": rec["info"].get("CLNSIG"),
            "status": "invalid" if rec["error"] else "unsupported",
            "reason": rec["error"]
            or "No verified assembly/transcript reference mapping is installed for this record.",
            "verdict": None,
            "pathogenicity_score": None,
            "confidence": None,
        }
        ref_allele, alt_allele = rec["ref"].upper(), rec["alt"].upper()
        key = (
            metadata.get("reference"),
            rec["chrom"].removeprefix("chr"),
            rec["pos"],
            ref_allele,
            alt_allele,
        )
        mapping = (verified_mappings or {}).get(key)
        if not rec["error"] and (
            ref_allele not in ("A", "C", "G", "T") or alt_allele not in ("A", "C", "G", "T")
        ):
            row["reason"] = (
                "Only biallelic SNVs can be scored. Full alleles are preserved for inspection."
            )
        elif not rec["error"] and mapping and mutation_predictor:
            from src.utils import get_reverse_complement

            sequence, position = mapping["sequence"], mapping["position_in_sequence"]
            ref = get_reverse_complement(ref_allele) if mapping["strand"] == "-" else ref_allele
            alt = get_reverse_complement(alt_allele) if mapping["strand"] == "-" else alt_allele
            if not 1 <= position <= len(sequence) or sequence[position - 1] != ref:
                row.update(
                    status="invalid", reason="REF does not match the verified transcript sequence."
                )
            else:
                pred = mutation_predictor.predict_mutation(
                    sequence,
                    position,
                    alt,
                    cds_start=mapping["cds_start"],
                    sequence_context="coding",
                )
                codon = pred.get("codon_info") or {}
                row.update(
                    status="scored",
                    reason="Exact reference-checked transcript mapping; score remains an unvalidated heuristic.",
                    transcript_id=mapping["transcript_id"],
                    gene_symbol=mapping["gene_symbol"],
                    verdict=pred["verdict"],
                    pathogenicity_score=pred["pathogenicity_score"],
                    comparison_score=pred["comparison_score"],
                    score_method=pred["score_method"],
                    mutation_type=codon.get("variant_type"),
                    hgvs_p=codon.get("hgvs_protein"),
                    wt_amino_acid=codon.get("aa_ref"),
                    mut_amino_acid=codon.get("aa_mut"),
                    grantham_distance=codon.get("grantham_score"),
                    grantham_class=codon.get("grantham_category"),
                    blosum62_score=codon.get("blosum62_score"),
                )
        results.append(row)
    return {
        "total_variants": len(results),
        "header_lines": header_lines,
        "variants": results,
        **{
            f"{state}_count": sum(r["status"] == state for r in results)
            for state in ("scored", "unsupported", "invalid")
        },
        "pathogenic_count": 0,
        "benign_count": 0,
        "vus_count": 0,
        "warnings": [
            "Database annotations come from the input file, not independent verification.",
            "Illustrative catalog sequences are never used to infer genomic consequences.",
        ],
    }

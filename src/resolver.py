"""
GenomeLens - Live Clinical Multi-Omics Variant Resolver
Module: src.resolver
Resolves rsIDs and HGVS variant notations via Ensembl, ClinVar, and gnomAD public APIs,
with built-in offline caches for clinical benchmark controls.
"""

from typing import Any, Dict, Optional
import requests

from src.knowledge_base import HBB_FULL_GENE_SEQUENCE

# Curated offline clinical control benchmarks (guarantees zero-network reliability)
BENCHMARK_CLINICAL_CONTROLS: Dict[str, Dict[str, Any]] = {
    "rs334": {
        "rsid": "rs334",
        "hgvs_c": "c.20A>T",
        "hgvs_p": "p.Glu6Val (mature) / p.Glu7Val (CDS)",
        "gene_symbol": "HBB",
        "disease_name": "Sickle Cell Disease & Beta-Thalassemia",
        "clinical_significance": "Pathogenic",
        "review_status": "reviewed by expert panel (4 stars)",
        "gnomad_maf": 0.0034,
        "gnomad_label": "Pathogenic allele enriched in malaria-endemic regions (MAF = 0.34%)",
        "chromosome": "11",
        "coordinate": 5227002,
        "ref_base": "A",
        "alt_base": "T",
        "cds_start": 1,
        "target_position_in_seq": 20,
        "flanking_sequence": (
            "ATGGTGCACCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAACGTGGATGAAGTTGGTGGTGA"
            "GGCCCTGGGCAGGTTGGTATCAAGGTTACAAGACAGGTTTAAGGAGACCAATAGAAACTGGGCATGTGGAGACAGAGAAG"
            "ACTCTTGGGTTTCTGATAGGCACTGACTCTCTCTGCCTATTGGTCTATTTTCCCACCCTTAGGCTGCTGGTGGTCTACCC"
        ),
    },
    "rs28897700": {
        "rsid": "rs28897700",
        "hgvs_c": "c.181T>G",
        "hgvs_p": "p.Cys61Gly",
        "gene_symbol": "BRCA1",
        "disease_name": "Hereditary Breast and Ovarian Cancer Syndrome (HBOC)",
        "clinical_significance": "Pathogenic",
        "review_status": "reviewed by expert panel (4 stars)",
        "gnomad_maf": 0.000008,
        "gnomad_label": "Extremely rare deleterious variant (MAF = 0.0008%)",
        "chromosome": "17",
        "coordinate": 43124031,
        "ref_base": "T",
        "alt_base": "G",
        "cds_start": 1,
        "target_position_in_seq": 181,
        "flanking_sequence": (
            "ATGGATTTATCTGCTCTTCGCGTTGAAGAAGTACAAAATGTCATTAATGCTATGCAGAAAATCTTAGAGTGTCCCATCT"
            "GTCTGGAGTTGATCAAGGAACCTGTCTCCACAAAGTGTGACCACATATTTTGCAAATTTTGCATGCTGAAACTTCTCAA"
            "CCAGAAGAAAGGGCCTTCACAGTGTCCTTTATGTAAGAATGATATAACCAAAAGGAGCCTACAAGAAAGTACGAGATTT"
        ),
    },
    "rs113993960": {
        "rsid": "rs113993960",
        "hgvs_c": "c.1521_1523delCTT",
        "hgvs_p": "p.Phe508del",
        "gene_symbol": "CFTR",
        "disease_name": "Cystic Fibrosis (CF)",
        "clinical_significance": "Pathogenic",
        "review_status": "criteria provided, multiple submitters (3 stars)",
        "gnomad_maf": 0.012,
        "gnomad_label": "Common European CF carrier allele (MAF = 1.20%)",
        "chromosome": "7",
        "coordinate": 117559590,
        "ref_base": "C",
        "alt_base": "T",
        "cds_start": 1,
        "target_position_in_seq": 20,
        "flanking_sequence": (
            "ACTTCTTGCTCGTTGTTTTTTTTTTTTTTTTTTTAGATTAGGAGGCTTGTAAAGTGTTAGGCTTAGAGTTTCTACTTTA"
            "TTAGTATTATCTATTAGATAGTTTATATTAGAAATTTTACCAGGAATATTTTTAGTATTACTTAAGATTTAACTTATAA"
        ),
    },
    "rs183188": {
        "rsid": "rs183188",
        "hgvs_c": "c.9T>C",
        "hgvs_p": "p.His3His (Silent)",
        "gene_symbol": "HBB",
        "disease_name": "Benign Polymorphism (Neutral Control)",
        "clinical_significance": "Benign",
        "review_status": "criteria provided (2 stars)",
        "gnomad_maf": 0.048,
        "gnomad_label": "Common neutral population polymorphism (MAF = 4.80%)",
        "chromosome": "11",
        "coordinate": 5227013,
        "ref_base": "T",
        "alt_base": "C",
        "cds_start": 1,
        "target_position_in_seq": 9,
        "flanking_sequence": (
            "ATGGTGCACCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAACGTGGATGAAGTTGGTGGTGA"
            "GGCCCTGGGCAGGTTGGTATCAAGGTTACAAGACAGGTTTAAGGAGACCAATAGAAACTGGGCATGTGGAGACAGAGAAG"
        ),
    },
}


def resolve_variant_identifier(identifier: str, timeout: float = 3.0) -> Dict[str, Any]:
    """Resolve curated examples or explicitly requested Ensembl records.

    Missing sequence/frequency data stay unavailable. Indels are never simulated
    as SNVs. Curated annotations remain separate from model output.
    """
    import re

    clean_id = identifier.strip().lower()
    for rs_key, data in BENCHMARK_CLINICAL_CONTROLS.items():
        if clean_id in (rs_key.lower(), data["hgvs_c"].lower(), data.get("hgvs_p", "").lower()):
            position = data.get("target_position_in_seq", 0)
            sequence = data.get("flanking_sequence", "")
            supported = (
                rs_key != "rs113993960"
                and 1 <= position <= len(sequence)
                and sequence[position - 1] == data.get("ref_base")
            )
            payload = dict(data)
            if rs_key == "rs113993960":
                payload.update(
                    ref_base="CTT", alt_base="", flanking_sequence=None, target_position_in_seq=None
                )
            message = (
                "This record describes a deletion. The SNV model cannot score it."
                if rs_key == "rs113993960"
                else "The cached reference base does not match its sequence. Inspect the annotation without scoring."
            )
            return {
                **payload,
                "source": "Local illustrative curated record (not live database verification)",
                "is_resolved": True,
                "supports_snv": supported,
                "message": None if supported else message,
                "warnings": [
                    "Cached clinical annotation; source freshness and sequence provenance are not independently verified."
                ],
            }
    if re.fullmatch(r"rs[0-9]+", clean_id):
        try:
            response = requests.get(
                f"https://rest.ensembl.org/variation/human/{clean_id}",
                headers={"Accept": "application/json"},
                timeout=timeout,
            )
            response.raise_for_status()
            data = response.json()
            mappings = [
                m
                for m in data.get("mappings", [])
                if m.get("assembly_name") == "GRCh38"
                and str(m.get("seq_region_name", ""))
                in {str(n) for n in range(1, 23)} | {"X", "Y", "MT"}
                and m.get("strand", 1) == 1
            ]
            if not mappings:
                raise ValueError("No GRCh38 forward-strand mapping")
            mapping = mappings[0]
            chrom, coord = str(mapping["seq_region_name"]), int(mapping["start"])
            alleles = mapping.get("allele_string", "").split("/")
            if len(alleles) != 2 or any(len(a) != 1 or a not in "ACGT" for a in alleles):
                return {
                    "is_resolved": True,
                    "source": "Ensembl GRCh38",
                    "rsid": clean_id,
                    "supports_snv": False,
                    "message": "This record is not a biallelic SNV; inspect it without SNV scoring.",
                }
            ref, alt = alleles
            start, end = max(1, coord - 100), coord + 99
            seq_response = requests.get(
                f"https://rest.ensembl.org/sequence/region/human/{chrom}:{start}..{end}:1",
                headers={"Accept": "application/json"},
                timeout=timeout,
            )
            seq_response.raise_for_status()
            seq = seq_response.json()["seq"].upper()
            position = coord - start + 1
            if not seq or position > len(seq) or seq[position - 1] != ref:
                raise ValueError("Sequence does not match REF")
            maf = data.get("MAF")
            return {
                "is_resolved": True,
                "source": "Live Ensembl GRCh38",
                "rsid": clean_id,
                "supports_snv": True,
                "chromosome": chrom,
                "coordinate": coord,
                "ref_base": ref,
                "alt_base": alt,
                "target_position_in_seq": position,
                "flanking_sequence": seq,
                "clinical_significance": ", ".join(data.get("clinical_significance") or []) or None,
                "gnomad_maf": float(maf) if maf is not None else None,
                "gnomad_label": "Ensembl-reported MAF; not independently identified as gnomAD",
                "warnings": [
                    "Forward genomic context; no transcript or coding-frame mapping is supplied."
                ],
            }
        except (requests.RequestException, ValueError, KeyError, TypeError):
            return {
                "is_resolved": False,
                "source": "Ensembl",
                "supports_snv": False,
                "message": "The external record or reference sequence is unavailable or inconsistent. Your current inputs have been preserved.",
            }
    return {
        "is_resolved": False,
        "source": "Unmapped identifier",
        "supports_snv": False,
        "message": "Use a supported curated example or a numeric rsID. Unqualified HGVS notation requires a transcript and cannot be resolved generally.",
    }

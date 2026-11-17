"""Local studio configuration; no network or model loading at import."""

import os
from pathlib import Path
from src.vcf_parser import VCF_MAX_BYTES, VCF_MAX_RECORDS

ROOT = Path(__file__).resolve().parent.parent
VERSION = "3.1.0"
LIMITS = {
    "classify": 5000,
    "mutation": 5000,
    "scan": 50000,
    "scan_windows": 1000,
    "amr": 20000,
    "vcf_records": VCF_MAX_RECORDS,
    "vcf_bytes": VCF_MAX_BYTES,
    "body_bytes": 2 * 1024 * 1024,
    "min_sequence": 20,
    "foundation_compare": 1000,
    "concurrent_analyses": 2,
}
ORIGINS = os.environ.get("GENOMELENS_ORIGINS", "http://127.0.0.1:5173,http://localhost:5173").split(
    ","
)

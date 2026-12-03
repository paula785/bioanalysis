"""Local studio configuration; no network or model loading at import."""

import os
from pathlib import Path
from src.vcf_parser import VCF_MAX_BYTES, VCF_MAX_RECORDS

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Load KEY=VALUE pairs from a local .env file without overriding process env."""
    if not path.is_file():
        return
    try:
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            if key:
                os.environ.setdefault(key, value)
    except OSError:
        pass


_load_dotenv(ROOT / ".env")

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
    "chat_messages": 24,
    "chat_message_chars": 4000,
    "chat_context_chars": 6000,
}
ORIGINS = os.environ.get("GENOMELENS_ORIGINS", "http://127.0.0.1:5173,http://localhost:5173").split(
    ","
)


def get_ai_config() -> dict:
    """Read AI assistant settings dynamically so tests and .env overrides take effect."""
    raw_timeout = os.environ.get("GENOMELENS_AI_TIMEOUT_SECONDS", "45").strip()
    try:
        timeout = max(5, min(180, int(raw_timeout)))
    except ValueError:
        timeout = 45
    return {
        "api_key": os.environ.get("GENOMELENS_AI_API_KEY", "").strip(),
        "base_url": os.environ.get(
            "GENOMELENS_AI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai"
        )
        .strip()
        .rstrip("/"),
        "model": os.environ.get("GENOMELENS_AI_MODEL", "gemini-3.5-flash-lite").strip()
        or "gemini-3.5-flash-lite",
        "timeout": timeout,
    }

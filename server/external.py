"""Explicit external requests, validated identifiers, bounded response sizes."""

import re
from functools import lru_cache
import requests
from server.errors import ApiError


def uniprot_id(value):
    value = value.upper()
    if not re.fullmatch(r"[A-Z0-9]{6,10}", value):
        raise ApiError("invalid_uniprot", "Use a 6–10 character UniProt accession.")
    return value


@lru_cache(maxsize=16)
def fetch_structure(accession):
    accession = uniprot_id(accession)
    try:
        with requests.get(
            f"https://alphafold.ebi.ac.uk/files/AF-{accession}-F1-model_v6.pdb",
            timeout=(3, 10),
            stream=True,
        ) as response:
            response.raise_for_status()
            chunks, size = [], 0
            for chunk in response.iter_content(65536):
                size += len(chunk)
                if size > 8 * 1024 * 1024:
                    raise ValueError("Structure exceeds 8 MiB")
                chunks.append(chunk)
            return b"".join(chunks)
    except (requests.RequestException, ValueError) as exc:
        raise ApiError(
            "structure_unavailable",
            "The external structure is unavailable. Open the AlphaFold entry or retry later.",
            502,
        ) from exc

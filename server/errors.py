"""Safe, consistent public errors and strict sequence normalization."""

from fastapi import HTTPException
from server.config import LIMITS


class ApiError(HTTPException):
    def __init__(self, code: str, message: str, status: int = 400, fields=None):
        super().__init__(status_code=status, detail=message)
        self.code = code
        self.fields = fields


def dna(raw: str, maximum: int, minimum: int = LIMITS["min_sequence"]) -> str:
    seq = "".join(raw.split()).upper()
    if not minimum <= len(seq) <= maximum:
        raise ApiError("sequence_length", f"Use {minimum:,}–{maximum:,} bases.")
    bad = [i + 1 for i, base in enumerate(seq) if base not in "ACGTN"]
    if bad:
        raise ApiError(
            "invalid_bases",
            "Only A, C, G, T and N are supported. Review invalid bases before replacing them.",
            fields={"positions": bad[:20]},
        )
    if set(seq) == {"N"}:
        raise ApiError("unknown_sequence", "The sequence contains only unknown bases.")
    return seq

"""
GenomeLens - Core Bioinformatics Utilities
Module: src.utils
Provides robust sequence validation, FASTA I/O, and biological metric calculations.
"""

import re
from typing import Dict, List, Tuple


# Canonical IUPAC Nucleotide Regex
_VALID_DNA_CHARS = set("ACGTN")
_DNA_CLEAN_REGEX = re.compile(r"[^ACGTN]")


def validate_dna_sequence(sequence: str, allow_ambiguous: bool = True) -> Tuple[bool, str, List[int]]:
    """
    Validates a DNA sequence against standard IUPAC nucleotide codes.

    Args:
        sequence: Raw input sequence string.
        allow_ambiguous: Whether to allow 'N' (unknown/ambiguous base).

    Returns:
        Tuple of:
          - is_valid (bool)
          - error_message (str)
          - invalid_indices (List[int]): 0-based indices of illegal characters.
    """
    if not sequence or len(sequence.strip()) == 0:
        return False, "Input sequence is empty.", []

    seq_clean = sequence.strip().upper()
    valid_set = _VALID_DNA_CHARS if allow_ambiguous else set("ACGT")

    invalid_indices = [i for i, char in enumerate(seq_clean) if char not in valid_set]

    if invalid_indices:
        sample_bad = [seq_clean[i] for i in invalid_indices[:5]]
        msg = f"Found {len(invalid_indices)} invalid character(s) at positions {invalid_indices[:5]}... Bad characters: {set(sample_bad)}"
        return False, msg, invalid_indices

    return True, "", []


def sanitize_dna_sequence(sequence: str, default_char: str = "N") -> str:
    """
    Sanitizes raw sequence text by converting to uppercase, stripping whitespace,
    and replacing non-canonical characters with `default_char`.
    """
    if not sequence:
        return ""
    # Strip whitespace, newlines, and numbers
    cleaned = "".join(sequence.split()).upper()
    # Replace non-ACGTN with default_char
    return _DNA_CLEAN_REGEX.sub(default_char, cleaned)


def calculate_gc_content(sequence: str) -> float:
    """
    Calculates GC percentage of a DNA sequence.
    Returns float in range [0.0, 100.0].
    """
    if not sequence:
        return 0.0
    seq = sequence.upper()
    g_count = seq.count("G")
    c_count = seq.count("C")
    valid_bases = sum(seq.count(b) for b in "ACGT")
    if valid_bases == 0:
        return 0.0
    return round(((g_count + c_count) / valid_bases) * 100.0, 2)


def get_reverse_complement(sequence: str) -> str:
    """
    Computes the reverse-complement of a DNA sequence.
    Supports A, C, G, T, N.
    """
    complement_map = str.maketrans("ACGTNacgtn", "TGCANtgcan")
    return sequence.translate(complement_map)[::-1]


def compute_sequence_stats(sequence: str) -> Dict[str, float]:
    """
    Computes summary biological statistics for a DNA sequence.
    """
    seq = sequence.upper()
    length = len(seq)
    if length == 0:
        return {"length": 0, "gc_content": 0.0, "a_pct": 0.0, "c_pct": 0.0, "g_pct": 0.0, "t_pct": 0.0, "n_pct": 0.0}

    counts = {b: seq.count(b) for b in "ACGTN"}
    return {
        "length": length,
        "gc_content": calculate_gc_content(seq),
        "a_pct": round((counts["A"] / length) * 100.0, 2),
        "c_pct": round((counts["C"] / length) * 100.0, 2),
        "g_pct": round((counts["G"] / length) * 100.0, 2),
        "t_pct": round((counts["T"] / length) * 100.0, 2),
        "n_pct": round((counts["N"] / length) * 100.0, 2),
    }


def parse_fasta(fasta_content: str) -> List[Tuple[str, str]]:
    """
    Parses FASTA format text and yields (header, sequence) pairs.
    Handles multi-line sequences and comments.
    """
    records = []
    current_header = ""
    current_seq_lines = []

    for line in fasta_content.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith(">"):
            if current_header or current_seq_lines:
                records.append((current_header, "".join(current_seq_lines).upper()))
                current_seq_lines = []
            current_header = line[1:].strip()
        else:
            current_seq_lines.append(line)

    if current_header or current_seq_lines:
        records.append((current_header, "".join(current_seq_lines).upper()))

    return records


def format_fasta(header: str, sequence: str, line_width: int = 70) -> str:
    """
    Formats a header and sequence into standard FASTA format.
    """
    lines = [f">{header}"]
    for i in range(0, len(sequence), line_width):
        lines.append(sequence[i:i + line_width])
    return "\n".join(lines)

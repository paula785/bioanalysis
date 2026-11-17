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


def validate_dna_sequence(
    sequence: str, allow_ambiguous: bool = True
) -> Tuple[bool, str, List[int]]:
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
        return {
            "length": 0,
            "gc_content": 0.0,
            "a_pct": 0.0,
            "c_pct": 0.0,
            "g_pct": 0.0,
            "t_pct": 0.0,
            "n_pct": 0.0,
        }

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


_GENBANK_SECTION_RE = re.compile(
    r"^\s*(?:LOCUS|DEFINITION|ACCESSION|VERSION|DBLINK|DBSOURCE|KEYWORDS|SOURCE|"
    r"ORGANISM|REFERENCE|COMMENT|FEATURES|CONTIG|ORIGIN|BASE\s+COUNT|//)\b"
)


def parse_fastq(fastq_content: str) -> List[Tuple[str, str]]:
    """
    Parses FASTQ format text (standard 4-line or multi-line wrapped records)
    and returns (header, uppercase_sequence) tuples.
    """
    records: List[Tuple[str, str]] = []
    lines = fastq_content.splitlines()
    i = 0
    total_lines = len(lines)

    while i < total_lines:
        line = lines[i].strip()
        if not line or not line.startswith("@"):
            i += 1
            continue

        header = line[1:].strip()
        i += 1

        seq_lines: List[str] = []
        while i < total_lines:
            seq_line = lines[i].strip()
            if seq_line.startswith("+"):
                break
            if seq_line:
                seq_lines.append("".join(seq_line.split()))
            i += 1

        if i >= total_lines or not lines[i].strip().startswith("+"):
            break

        # Consume '+' separator line
        i += 1
        sequence = "".join(seq_lines).upper()
        target_len = len(sequence)

        # Consume quality lines matching the sequence length
        qual_len = 0
        while i < total_lines and qual_len < target_len:
            qual_line = "".join(lines[i].split())
            if qual_line:
                qual_len += len(qual_line)
            i += 1

        # Consume an empty quality line when the sequence itself is empty
        if target_len == 0 and i < total_lines and not lines[i].strip():
            i += 1

        records.append((header, sequence))

    return records


def _format_genbank_header(locus: str, def_lines: List[str], index: int) -> str:
    """Formats a GenBank record header from LOCUS and DEFINITION metadata."""
    definition = " ".join(def_lines).strip()
    if definition == ".":
        definition = ""
    if locus and definition and definition != locus:
        return f"{locus} - {definition}"
    return locus or definition or f"Record {index + 1}"


def parse_genbank(gb_content: str) -> List[Tuple[str, str]]:
    """
    Parses single or multi-record GenBank flat files (LOCUS, DEFINITION, and
    ORIGIN ... // blocks) and returns (header, uppercase_sequence) tuples.
    """
    records: List[Tuple[str, str]] = []
    locus = ""
    def_lines: List[str] = []
    def_indent = 0
    in_definition = False
    in_origin = False
    seq_parts: List[str] = []

    def flush_record() -> None:
        nonlocal locus, def_lines, in_definition, in_origin, seq_parts
        header = _format_genbank_header(locus, def_lines, len(records))
        records.append((header, "".join(seq_parts).upper()))
        locus = ""
        def_lines = []
        in_definition = False
        in_origin = False
        seq_parts = []

    for raw_line in gb_content.splitlines():
        stripped = raw_line.strip()
        indent = len(raw_line) - len(raw_line.lstrip())

        if in_origin:
            if stripped == "//" or stripped.startswith("//"):
                flush_record()
                continue
            if re.match(r"^\s*LOCUS\s+\S+", raw_line):
                flush_record()
            else:
                seq_parts.append(re.sub(r"[\d\s]+", "", raw_line))
                continue

        if not stripped:
            in_definition = False
            continue

        if (
            in_definition
            and indent > def_indent
            and not re.match(r"^\s*(?:ORIGIN(?:\s|$)|//)", raw_line)
        ):
            def_lines.append(stripped)
            continue

        locus_match = re.match(r"^\s*LOCUS(?:\s+(\S+))?", raw_line)
        if locus_match:
            locus = locus_match.group(1) or ""
            def_lines = []
            in_definition = False
            in_origin = False
            seq_parts = []
            continue

        def_match = re.match(r"^\s*DEFINITION(?:\s+(.*))?$", raw_line)
        if def_match:
            in_definition = True
            def_indent = indent
            first_def = (def_match.group(1) or "").strip()
            def_lines = [first_def] if first_def else []
            continue

        if re.match(r"^\s*ORIGIN(?:\s|$)", raw_line):
            in_origin = True
            in_definition = False
            continue

        if in_definition:
            if _GENBANK_SECTION_RE.match(raw_line) or stripped == "//":
                in_definition = False
            else:
                def_lines.append(stripped)

    if in_origin:
        flush_record()

    return records


def format_fasta(header: str, sequence: str, line_width: int = 70) -> str:
    """
    Formats a header and sequence into standard FASTA format.
    """
    lines = [f">{header}"]
    for i in range(0, len(sequence), line_width):
        lines.append(sequence[i : i + line_width])
    return "\n".join(lines)

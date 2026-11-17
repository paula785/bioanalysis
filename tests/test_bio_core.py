"""
GenomeLens - Unit Tests for Bio Core and Encoding
"""

import numpy as np
import pytest

from src.utils import (
    validate_dna_sequence,
    sanitize_dna_sequence,
    calculate_gc_content,
    get_reverse_complement,
    compute_sequence_stats,
    parse_fasta,
    parse_fastq,
    parse_genbank,
    format_fasta,
)
from src.encoding import (
    one_hot_encode,
    one_hot_decode,
    extract_kmers,
    compute_kmer_frequencies,
    kmer_to_vector,
)


def test_validate_dna_valid():
    valid, msg, bad = validate_dna_sequence("ATGCGATCGAT")
    assert valid is True
    assert msg == ""
    assert len(bad) == 0


def test_validate_dna_invalid():
    valid, msg, bad = validate_dna_sequence("ATGCX123GAT")
    assert valid is False
    assert len(bad) == 4  # X, 1, 2, 3


def test_validate_dna_empty():
    valid, msg, bad = validate_dna_sequence("")
    assert valid is False


def test_sanitize_dna():
    raw = "  atgc \n 123 x y z "
    cleaned = sanitize_dna_sequence(raw, default_char="N")
    assert cleaned == "ATGCNNNNNN"


def test_gc_content():
    assert calculate_gc_content("CGCG") == 100.0
    assert calculate_gc_content("ATAT") == 0.0
    assert calculate_gc_content("ATGC") == 50.0
    assert calculate_gc_content("") == 0.0


def test_reverse_complement():
    assert get_reverse_complement("ATGC") == "GCAT"
    assert get_reverse_complement("AATT") == "AATT"
    assert get_reverse_complement("ATN") == "NAT"


def test_sequence_stats():
    stats = compute_sequence_stats("ATGCG")
    assert stats["length"] == 5
    assert stats["gc_content"] == 60.0
    assert stats["a_pct"] == 20.0
    assert stats["t_pct"] == 20.0
    assert stats["g_pct"] == 40.0
    assert stats["c_pct"] == 20.0


def test_fasta_parser():
    fasta_text = """>seq1 Homo sapiens
ATGC
ATGC
>seq2 Escherichia coli
CGTA
"""
    records = parse_fasta(fasta_text)
    assert len(records) == 2
    assert records[0] == ("seq1 Homo sapiens", "ATGCATGC")
    assert records[1] == ("seq2 Escherichia coli", "CGTA")


def test_one_hot_encode_decode():
    seq = "ACGTN"
    encoded = one_hot_encode(seq, channel_first=True)
    assert encoded.shape == (4, 5)
    # A
    assert np.all(encoded[:, 0] == [1, 0, 0, 0])
    # C
    assert np.all(encoded[:, 1] == [0, 1, 0, 0])
    # G
    assert np.all(encoded[:, 2] == [0, 0, 1, 0])
    # T
    assert np.all(encoded[:, 3] == [0, 0, 0, 1])
    # N (equal 0.25)
    assert np.all(encoded[:, 4] == [0.25, 0.25, 0.25, 0.25])

    decoded = one_hot_decode(encoded[:, :4], channel_first=True)
    assert decoded == "ACGT"


def test_one_hot_fixed_length():
    seq = "ATGC"
    encoded = one_hot_encode(seq, max_length=10, channel_first=True)
    assert encoded.shape == (4, 10)
    # Right-padding should be all 0s
    assert np.all(encoded[:, 4:] == 0)


def test_kmer_extraction_and_vector():
    seq = "ATGCGAT"
    kmers = extract_kmers(seq, k=3)
    assert len(kmers) == 5
    assert kmers[0] == "ATG"
    assert kmers[1] == "TGC"

    vec = kmer_to_vector(seq, k=3)
    assert vec.shape == (64,)
    assert np.isclose(vec.sum(), 1.0)


def test_fastq_parser_standard():
    fastq_text = """@read1 Homo sapiens chr1
atgcgatc
+
IIIIIIII
@read2 Escherichia coli
CGTA
+read2
JJJJ
"""
    records = parse_fastq(fastq_text)
    assert len(records) == 2
    assert records[0] == ("read1 Homo sapiens chr1", "ATGCGATC")
    assert records[1] == ("read2 Escherichia coli", "CGTA")


def test_fastq_parser_multiline_with_at_and_plus_quality():
    fastq_text = """@wrap1 paired read
atgc
cgta
+wrap1
@III
+JJJ
@read2
TTTTAAAA
+
FFFFFFFF
"""
    records = parse_fastq(fastq_text)
    assert records == [
        ("wrap1 paired read", "ATGCCGTA"),
        ("read2", "TTTTAAAA"),
    ]


def test_fastq_parser_edge_cases():
    assert parse_fastq("") == []
    assert parse_fastq("   \n\n  ") == []
    empty_seq = "@empty_read\n\n+\n\n@non_empty\nACGT\n+\nIIII\n"
    assert parse_fastq(empty_seq) == [
        ("empty_read", ""),
        ("non_empty", "ACGT"),
    ]
    truncated = "@incomplete\nACGT\n"
    assert parse_fastq(truncated) == []


def test_genbank_parser_single_and_multi():
    gb_text = """LOCUS       SCU49845     5028 bp    DNA     linear   PLN 21-JUN-1999
DEFINITION  Saccharomyces cerevisiae TCP1-beta gene, partial cds;
            complete sequence.
ACCESSION   U49845
FEATURES             Location/Qualifiers
     source          1..18
ORIGIN
        1 gatcctccat atacaacg
       19 gtatctccac
//
LOCUS       NM_000518    12 bp    mRNA    linear   PRI 01-JAN-2024
DEFINITION  Homo sapiens HBB mRNA.
ORIGIN
        1 acatttgctt ct
//
"""
    records = parse_genbank(gb_text)
    assert len(records) == 2
    assert records[0] == (
        "SCU49845 - Saccharomyces cerevisiae TCP1-beta gene, partial cds; complete sequence.",
        "GATCCTCCATATACAACGGTATCTCCAC",
    )
    assert records[1] == (
        "NM_000518 - Homo sapiens HBB mRNA.",
        "ACATTTGCTTCT",
    )


def test_genbank_parser_locus_only_and_indented():
    gb_text = """
        LOCUS       ONLY_LOCUS   8 bp DNA
        ORIGIN
                1 atgc cgta
        //
    """
    records = parse_genbank(gb_text)
    assert records == [("ONLY_LOCUS", "ATGCCGTA")]
    assert parse_genbank(">fasta\nATGC") == []

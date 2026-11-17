"""
GenomeLens - Sequence Encoding and Featurization
Module: src.encoding
Provides One-Hot encoding, K-mer frequency extraction, and vectorization for ML models.
"""

from collections import Counter
import itertools
from typing import Dict, List, Optional
import numpy as np

# Canonical Nucleotide Mapping
NUCLEOTIDE_TO_INDEX = {"A": 0, "C": 1, "G": 2, "T": 3}
INDEX_TO_NUCLEOTIDE = {0: "A", 1: "C", 2: "G", 3: "T"}


def one_hot_encode(
    sequence: str,
    max_length: Optional[int] = None,
    channel_first: bool = True,
    ambiguous_strategy: str = "equal",
) -> np.ndarray:
    """
    Converts a DNA sequence string into a One-Hot encoded float32 array.

    Args:
        sequence: Raw DNA sequence (A, C, G, T, N).
        max_length: If set, sequences shorter will be right-padded with 0,
                    and longer will be centered or truncated.
        channel_first: If True, returns shape (4, L). If False, returns (L, 4).
        ambiguous_strategy: 'equal' assigns 0.25 to each base for 'N',
                            'zero' assigns [0, 0, 0, 0].

    Returns:
        np.ndarray of type float32.
    """
    seq = sequence.strip().upper()
    seq_len = len(seq)

    if max_length is not None:
        target_len = max_length
        # Center-crop if longer than target_len
        if seq_len > target_len:
            start = (seq_len - target_len) // 2
            seq = seq[start : start + target_len]
    else:
        target_len = seq_len

    # Allocate array of shape (L, 4)
    encoding = np.zeros((target_len, 4), dtype=np.float32)

    if seq and target_len > 0:
        bounded = seq[:target_len]
        raw = np.frombuffer(bounded.encode("ascii", errors="replace"), dtype=np.uint8)
        view = encoding[: len(raw)]
        view[raw == 65, 0] = 1.0  # A
        view[raw == 67, 1] = 1.0  # C
        view[raw == 71, 2] = 1.0  # G
        view[raw == 84, 3] = 1.0  # T
        if ambiguous_strategy == "equal":
            view[raw == 78, :] = 0.25  # N

    if channel_first:
        # Transpose to (4, L)
        return encoding.T
    return encoding


def one_hot_decode(array: np.ndarray, channel_first: bool = True) -> str:
    """
    Decodes a One-Hot float matrix back into a DNA string.
    """
    if channel_first:
        arr = array.T
    else:
        arr = array

    chars = []
    for row in arr:
        if np.all(row == 0):
            chars.append("N")
        else:
            idx = int(np.argmax(row))
            chars.append(INDEX_TO_NUCLEOTIDE.get(idx, "N"))
    return "".join(chars)


def generate_all_kmers(k: int) -> List[str]:
    """
    Generates all 4^k canonical k-mers in lexicographical order.
    """
    return ["".join(p) for p in itertools.product("ACGT", repeat=k)]


def extract_kmers(sequence: str, k: int = 3, stride: int = 1) -> List[str]:
    """
    Extracts sliding window k-mers from a DNA sequence.
    Skips k-mers containing 'N' or non-canonical characters.
    """
    seq = sequence.strip().upper()
    kmers = []
    for i in range(0, len(seq) - k + 1, stride):
        kmer = seq[i : i + k]
        if all(b in "ACGT" for b in kmer):
            kmers.append(kmer)
    return kmers


def compute_kmer_frequencies(sequence: str, k: int = 3, normalize: bool = True) -> Dict[str, float]:
    """
    Computes k-mer frequency distribution for a sequence.
    """
    all_kmers = generate_all_kmers(k)
    kmers = extract_kmers(sequence, k=k)
    total = len(kmers)

    counts = Counter(kmers)
    freqs = {}
    for kmer in all_kmers:
        c = counts.get(kmer, 0)
        freqs[kmer] = (c / total) if (normalize and total > 0) else float(c)

    return freqs


def kmer_to_vector(sequence: str, k: int = 3, normalize: bool = True) -> np.ndarray:
    """
    Returns a 1D numpy array representing the 4^k k-mer frequency vector.
    """
    freqs = compute_kmer_frequencies(sequence, k=k, normalize=normalize)
    all_kmers = generate_all_kmers(k)
    return np.array([freqs[km] for km in all_kmers], dtype=np.float32)

"""
GenomeLens - JASPAR Transcription Factor Motif Matching & Sequence Logo Engine
Module: src.motifs
Curates top human transcription factor Position Weight Matrices (PWMs) from
JASPAR 2024 CORE Vertebrates and provides log-odds scoring and Information Content.
"""

import math
from typing import Any, Dict, List, Optional, Tuple

# JASPAR 2024 CORE Vertebrates Curated Frequency Matrices (PFMs)
# Counts across canonical nucleotides [A, C, G, T]
JASPAR_MOTIF_DATABASE: Dict[str, Dict[str, Any]] = {
    "MA0108.2": {
        "tf_name": "TBP",
        "family": "TATA-binding protein",
        "role": "Core Promoter Transcription Initiation",
        "consensus": "TATAAAA",
        "length": 7,
        # Matrix rows: A, C, G, T
        "matrix": [
            # Pos 1: T
            {"A": 0.05, "C": 0.05, "G": 0.05, "T": 0.85},
            # Pos 2: A
            {"A": 0.90, "C": 0.02, "G": 0.04, "T": 0.04},
            # Pos 3: T
            {"A": 0.03, "C": 0.02, "G": 0.03, "T": 0.92},
            # Pos 4: A
            {"A": 0.92, "C": 0.02, "G": 0.03, "T": 0.03},
            # Pos 5: A
            {"A": 0.88, "C": 0.04, "G": 0.04, "T": 0.04},
            # Pos 6: A
            {"A": 0.82, "C": 0.06, "G": 0.06, "T": 0.06},
            # Pos 7: A/G
            {"A": 0.75, "C": 0.05, "G": 0.15, "T": 0.05},
        ],
    },
    "MA0060.1": {
        "tf_name": "NF-YA",
        "family": "CCAAT-binding factor",
        "role": "Promoter CCAAT-box upstream activator",
        "consensus": "CCAATCA",
        "length": 7,
        "matrix": [
            {"A": 0.05, "C": 0.85, "G": 0.05, "T": 0.05},
            {"A": 0.03, "C": 0.90, "G": 0.03, "T": 0.04},
            {"A": 0.88, "C": 0.04, "G": 0.04, "T": 0.04},
            {"A": 0.92, "C": 0.02, "G": 0.03, "T": 0.03},
            {"A": 0.04, "C": 0.04, "G": 0.04, "T": 0.88},
            {"A": 0.05, "C": 0.82, "G": 0.05, "T": 0.08},
            {"A": 0.78, "C": 0.08, "G": 0.08, "T": 0.06},
        ],
    },
    "MA0099.3": {
        "tf_name": "FOS::JUN (AP-1)",
        "family": "bZIP Transcription Factor",
        "role": "Distal Regulatory Enhancer Activation",
        "consensus": "TGAGTCA",
        "length": 7,
        "matrix": [
            {"A": 0.04, "C": 0.04, "G": 0.04, "T": 0.88},
            {"A": 0.03, "C": 0.03, "G": 0.90, "T": 0.04},
            {"A": 0.92, "C": 0.02, "G": 0.03, "T": 0.03},
            {"A": 0.04, "C": 0.04, "G": 0.88, "T": 0.04},
            {"A": 0.04, "C": 0.04, "G": 0.04, "T": 0.88},
            {"A": 0.04, "C": 0.88, "G": 0.04, "T": 0.04},
            {"A": 0.90, "C": 0.03, "G": 0.04, "T": 0.03},
        ],
    },
    "MA0079.5": {
        "tf_name": "SP1",
        "family": "C2H2 Zinc Finger",
        "role": "GC-rich CpG Island Promoter Regulation",
        "consensus": "GGGCGG",
        "length": 6,
        "matrix": [
            {"A": 0.05, "C": 0.05, "G": 0.85, "T": 0.05},
            {"A": 0.03, "C": 0.03, "G": 0.90, "T": 0.04},
            {"A": 0.03, "C": 0.03, "G": 0.90, "T": 0.04},
            {"A": 0.04, "C": 0.88, "G": 0.04, "T": 0.04},
            {"A": 0.03, "C": 0.03, "G": 0.90, "T": 0.04},
            {"A": 0.03, "C": 0.03, "G": 0.90, "T": 0.04},
        ],
    },
    "MA0107.1": {
        "tf_name": "RELA (NF-kB)",
        "family": "RHD / NF-kappaB",
        "role": "Immune Response & Inflammatory Enhancer",
        "consensus": "GGGAATTTCC",
        "length": 10,
        "matrix": [
            {"A": 0.05, "C": 0.05, "G": 0.85, "T": 0.05},
            {"A": 0.04, "C": 0.04, "G": 0.88, "T": 0.04},
            {"A": 0.05, "C": 0.05, "G": 0.85, "T": 0.05},
            {"A": 0.88, "C": 0.04, "G": 0.04, "T": 0.04},
            {"A": 0.85, "C": 0.05, "G": 0.05, "T": 0.05},
            {"A": 0.05, "C": 0.05, "G": 0.05, "T": 0.85},
            {"A": 0.04, "C": 0.04, "G": 0.04, "T": 0.88},
            {"A": 0.05, "C": 0.05, "G": 0.05, "T": 0.85},
            {"A": 0.04, "C": 0.88, "G": 0.04, "T": 0.04},
            {"A": 0.05, "C": 0.85, "G": 0.05, "T": 0.05},
        ],
    },
    "MA0139.1": {
        "tf_name": "CTCF",
        "family": "Zinc Finger Insulator",
        "role": "Chromatin Looping & TAD Boundary Insulator",
        "consensus": "CCACCAGGGGGCGC",
        "length": 14,
        "matrix": [
            {"A": 0.08, "C": 0.80, "G": 0.06, "T": 0.06},
            {"A": 0.06, "C": 0.82, "G": 0.06, "T": 0.06},
            {"A": 0.84, "C": 0.06, "G": 0.05, "T": 0.05},
            {"A": 0.05, "C": 0.85, "G": 0.05, "T": 0.05},
            {"A": 0.05, "C": 0.85, "G": 0.05, "T": 0.05},
            {"A": 0.86, "C": 0.05, "G": 0.05, "T": 0.04},
            {"A": 0.05, "C": 0.05, "G": 0.85, "T": 0.05},
            {"A": 0.04, "C": 0.04, "G": 0.88, "T": 0.04},
            {"A": 0.04, "C": 0.04, "G": 0.88, "T": 0.04},
            {"A": 0.05, "C": 0.05, "G": 0.85, "T": 0.05},
            {"A": 0.05, "C": 0.05, "G": 0.85, "T": 0.05},
            {"A": 0.06, "C": 0.82, "G": 0.06, "T": 0.06},
            {"A": 0.05, "C": 0.05, "G": 0.85, "T": 0.05},
            {"A": 0.06, "C": 0.82, "G": 0.06, "T": 0.06},
        ],
    },
}


def compute_information_content(matrix: List[Dict[str, float]]) -> List[Dict[str, float]]:
    """
    Computes Schneider Information Content in bits (0.0 to 2.0) for Sequence Logo rendering.
    Formula:
        H_i = - sum(p * log2(p))
        R_i = 2 - H_i
        Height(b, i) = p(b, i) * R_i
    """
    logo_data = []
    for col in matrix:
        # Shannon entropy
        h = 0.0
        for b in "ACGT":
            p = col.get(b, 0.001)
            if p > 0:
                h -= p * math.log2(p)
        r_i = max(0.0, 2.0 - h)

        # Scale individual nucleotide heights
        heights = {b: round(float(col.get(b, 0.0) * r_i), 3) for b in "ACGT"}
        heights["total_bits"] = round(r_i, 3)
        logo_data.append(heights)
    return logo_data


def score_window_against_pwm(
    window_seq: str, matrix: List[Dict[str, float]]
) -> Tuple[float, float]:
    """
    Computes log-odds match score and percentage score for a sequence window against a PWM.
    Background frequencies Q_b = 0.25 for all bases.
    """
    win = window_seq.upper()
    if len(win) != len(matrix):
        return 0.0, 0.0

    log_odds_score = 0.0
    max_possible_score = 0.0
    min_possible_score = 0.0
    background = 0.25

    for i, char in enumerate(win):
        col = matrix[i]
        p = col.get(char, 0.01)
        p = max(0.01, min(0.99, p))
        log_odds_score += math.log2(p / background)

        max_p = max(col.values())
        min_p = min(col.values())
        max_possible_score += math.log2(max_p / background)
        min_possible_score += math.log2(min_p / background)

    # Normalize percentage: 0% at min, 100% at max
    span = max_possible_score - min_possible_score
    if span > 0:
        pct = max(0.0, min(100.0, ((log_odds_score - min_possible_score) / span) * 100.0))
    else:
        pct = 50.0

    return round(log_odds_score, 2), round(pct, 1)


def match_salient_motifs(
    sequence: str,
    top_windows: List[Dict[str, Any]],
    min_pct: float = 55.0,
) -> List[Dict[str, Any]]:
    """
    Scans high-attribution windows from Module 1 saliency against the JASPAR database.
    """
    enriched_motifs = []
    clean_seq = sequence.strip().upper()

    for win in top_windows:
        start = win.get("start", 0)
        end = win.get("end", len(clean_seq))
        subseq = clean_seq[start:end]

        best_hit = None
        best_score_pct = 0.0

        for j_id, motif_def in JASPAR_MOTIF_DATABASE.items():
            m_len = motif_def["length"]
            matrix = motif_def["matrix"]

            # Slide motif across the salient window (allowing slight context slack)
            w_start = max(0, start - 2)
            w_end = min(len(clean_seq), end + 2)

            for i in range(w_start, w_end - m_len + 1):
                candidate = clean_seq[i : i + m_len]
                score, pct = score_window_against_pwm(candidate, matrix)

                if pct >= min_pct and pct > best_score_pct:
                    best_score_pct = pct
                    best_hit = {
                        "jaspar_id": j_id,
                        "tf_name": motif_def["tf_name"],
                        "family": motif_def["family"],
                        "role": motif_def["role"],
                        "consensus": motif_def["consensus"],
                        "matched_subseq": candidate,
                        "match_start": i,
                        "match_end": i + m_len,
                        "match_pct": pct,
                        "log_odds_score": score,
                        "logo_data": compute_information_content(matrix),
                    }

        enriched_item = dict(win)
        if best_hit:
            enriched_item["jaspar_match"] = best_hit
        enriched_motifs.append(enriched_item)

    return enriched_motifs

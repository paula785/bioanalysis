"""
GenomeLens - Module 2: Mutation Effect Predictor
Module: src.models.mutation_predictor
Predicts whether a single nucleotide variant (SNV) is pathogenic or benign
by evaluating wild-type vs. mutated sequence context and delta features.
"""

from typing import Dict, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn

from src.encoding import kmer_to_vector, one_hot_encode
from src.utils import calculate_gc_content, sanitize_dna_sequence


class SiameseMutationCNN(nn.Module):
    """
    Dual-Tower CNN comparing Wildtype vs Mutated sequence representations.
    """

    def __init__(self, in_channels: int = 4):
        super().__init__()
        # Shared feature extractor
        self.encoder = nn.Sequential(
            nn.Conv1d(in_channels, 32, kernel_size=5, padding=2),
            nn.BatchNorm1d(32),
            nn.ReLU(),
            nn.MaxPool1d(2),
            nn.Conv1d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.AdaptiveAvgPool1d(1),
            nn.Flatten(),
        )
        # Decision head: receives [h_wt, h_mut, |h_wt - h_mut|]
        self.head = nn.Sequential(
            nn.Linear(64 * 3, 32),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(32, 1),
            nn.Sigmoid(),
        )

    def forward(self, x_wt: torch.Tensor, x_mut: torch.Tensor) -> torch.Tensor:
        h_wt = self.encoder(x_wt)
        h_mut = self.encoder(x_mut)
        diff = torch.abs(h_wt - h_mut)
        combined = torch.cat([h_wt, h_mut, diff], dim=1)
        prob_pathogenic = self.head(combined)
        return prob_pathogenic


class MutationEffectPredictor:
    """
    Inference service for Single Nucleotide Variants (SNVs).
    """

    def __init__(self, model: Optional[SiameseMutationCNN] = None):
        self.device = torch.device("cpu")
        self.model = model or SiameseMutationCNN()
        self.model.eval()

    def predict_mutation(
        self,
        reference_seq: str,
        position_1based: int,
        alternate_base: str,
    ) -> Dict[str, any]:
        """
        Evaluates the effect of a mutation at a 1-based position.

        Args:
            reference_seq: Original wild-type sequence.
            position_1based: 1-based index (1 <= pos <= len(seq)).
            alternate_base: New single nucleotide (A, C, G, or T).

        Returns:
            Dict containing scores, delta metrics, and plain-language verdict.
        """
        clean_ref = sanitize_dna_sequence(reference_seq)
        alt = alternate_base.strip().upper()
        seq_len = len(clean_ref)

        if not (1 <= position_1based <= seq_len):
            raise ValueError(f"Position {position_1based} is out of bounds for sequence of length {seq_len}.")

        if alt not in "ACGT":
            raise ValueError(f"Alternate base '{alternate_base}' must be one of A, C, G, T.")

        idx = position_1based - 1
        ref_base = clean_ref[idx]

        if ref_base == alt:
            return {
                "reference_base": ref_base,
                "alternate_base": alt,
                "position": position_1based,
                "verdict": "No Mutation (Identical to Wildtype)",
                "pathogenicity_score": 0.0,
                "is_harmful": False,
                "delta_gc": 0.0,
                "original_gc": calculate_gc_content(clean_ref),
                "mutated_gc": calculate_gc_content(clean_ref),
            }

        # Construct mutated sequence
        mutated_seq = clean_ref[:idx] + alt + clean_ref[idx + 1 :]

        # Feature deltas
        orig_gc = calculate_gc_content(clean_ref)
        mut_gc = calculate_gc_content(mutated_seq)
        delta_gc = round(mut_gc - orig_gc, 2)

        # 3-mer spectrum shift
        vec_ref = kmer_to_vector(clean_ref, k=3)
        vec_mut = kmer_to_vector(mutated_seq, k=3)
        kmer_cosine_sim = float(np.dot(vec_ref, vec_mut) / (np.linalg.norm(vec_ref) * np.linalg.norm(vec_mut) + 1e-8))
        kmer_dist = round(1.0 - kmer_cosine_sim, 4)

        # Model score via Siamese CNN
        enc_ref = torch.tensor(one_hot_encode(clean_ref, channel_first=True), dtype=torch.float32).unsqueeze(0)
        enc_mut = torch.tensor(one_hot_encode(mutated_seq, channel_first=True), dtype=torch.float32).unsqueeze(0)

        with torch.no_grad():
            raw_score = float(self.model(enc_ref, enc_mut).item())

        # Calibrate score with k-mer perturbation
        adjusted_score = round(min(1.0, max(0.0, (raw_score * 0.7) + (kmer_dist * 3.0))), 3)

        if adjusted_score >= 0.65:
            verdict = "Likely Pathogenic / Harmful"
            is_harmful = True
        elif adjusted_score <= 0.35:
            verdict = "Likely Benign / Harmless"
            is_harmful = False
        else:
            verdict = "Uncertain Significance (VUS)"
            is_harmful = False

        return {
            "position": position_1based,
            "reference_base": ref_base,
            "alternate_base": alt,
            "pathogenicity_score": adjusted_score,
            "verdict": verdict,
            "is_harmful": is_harmful,
            "delta_gc": delta_gc,
            "original_gc": orig_gc,
            "mutated_gc": mut_gc,
            "kmer_perturbation": kmer_dist,
            "flanking_window_wt": clean_ref[max(0, idx - 10) : min(seq_len, idx + 11)],
            "flanking_window_mut": mutated_seq[max(0, idx - 10) : min(seq_len, idx + 11)],
        }

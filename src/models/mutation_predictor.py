"""
GenomeLens - Module 2: Mutation Effect Predictor
Module: src.models.mutation_predictor
Predicts whether a single nucleotide variant (SNV) is pathogenic or benign
by evaluating wild-type vs. mutated sequence context and delta features.
"""

from pathlib import Path
from typing import Any, Dict, Optional, Tuple
import json
import numpy as np
import torch
import torch.nn as nn

from src.encoding import kmer_to_vector, one_hot_encode
from src.utils import calculate_gc_content, validate_dna_sequence
from src.translation import predict_codon_consequence

DEFAULT_MUTATION_WEIGHTS = (
    Path(__file__).resolve().parent.parent.parent / "saved_models" / "mutation_siamese.pt"
)
METRICS_FILE = Path(__file__).resolve().parent.parent.parent / "saved_models" / "metrics.json"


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

    def __init__(
        self, model: Optional[SiameseMutationCNN] = None, weights_path: Optional[str] = None
    ):
        self.device = torch.device("cpu")
        self.model = model or SiameseMutationCNN()
        self.has_trained_weights = False
        self.weights_path = weights_path or (
            str(DEFAULT_MUTATION_WEIGHTS) if DEFAULT_MUTATION_WEIGHTS.exists() else None
        )

        if self.weights_path and Path(self.weights_path).exists():
            state_dict = torch.load(self.weights_path, map_location=self.device, weights_only=True)
            self.model.load_state_dict(state_dict)
            self.has_trained_weights = True

        self.model.eval()

    def model_card(self) -> Dict[str, Any]:
        """Returns model metadata, evaluation metrics, and licensing info."""
        metrics = {}
        if METRICS_FILE.exists():
            try:
                data = json.loads(METRICS_FILE.read_text(encoding="utf-8"))
                metrics = data.get("module2_mutation", {})
            except Exception:
                pass
        return {
            "model_name": "Module 2: Mutation Effect Predictor",
            "architecture": "Siamese Dual-Tower 1D-CNN + Delta K-mer Scoring",
            "has_trained_weights": self.has_trained_weights,
            "weights_path": self.weights_path,
            "metrics": metrics,
            "benchmark_dataset": "Synthetic motif-disruption pairs; not a ClinVar evaluation",
            "license": "MIT (Open Source)",
        }

    def predict_mutation(
        self,
        reference_seq: str,
        position_1based: int,
        alternate_base: str,
        cds_start: int = 1,
        sequence_context: str = "unspecified",
    ) -> Dict[str, Any]:
        """
        Evaluates the effect of a mutation at a 1-based position.

        Args:
            reference_seq: Original wild-type sequence.
            position_1based: 1-based index (1 <= pos <= len(seq)).
            alternate_base: New single nucleotide (A, C, G, or T).
            cds_start: 1-based start index of the coding sequence (default: 1).

        Returns:
            Dict containing scores, delta metrics, codon consequences, and plain-language verdict.
        """
        if not self.has_trained_weights:
            raise RuntimeError("Trained mutation weights are unavailable.")
        clean_ref = "".join(reference_seq.split()).upper()
        if not validate_dna_sequence(clean_ref)[0]:
            raise ValueError("Reference contains invalid DNA bases.")
        alt = alternate_base.strip().upper()
        seq_len = len(clean_ref)

        if not (1 <= position_1based <= seq_len):
            raise ValueError(
                f"Position {position_1based} is out of bounds for sequence of length {seq_len}."
            )

        if len(alt) != 1 or alt not in "ACGT":
            raise ValueError(f"Alternate base '{alternate_base}' must be one of A, C, G, T.")

        idx = position_1based - 1
        ref_base = clean_ref[idx]

        # Codon & Central Dogma consequence analysis
        if sequence_context == "coding" and not 1 <= cds_start <= seq_len:
            raise ValueError("Coding start must lie within the reference sequence.")
        codon_info = (
            predict_codon_consequence(
                clean_ref,
                position_1based=position_1based,
                alt_base=alt,
                cds_start=cds_start,
            )
            if sequence_context == "coding"
            else None
        )

        if ref_base == alt:
            return {
                "reference_base": ref_base,
                "alternate_base": alt,
                "position": position_1based,
                "verdict": "No Mutation (Identical to Wildtype)",
                "pathogenicity_score": 0.0,
                "comparison_score": 0.0,
                "score_method": "identity",
                "raw_model_score": None,
                "is_harmful": False,
                "delta_gc": 0.0,
                "original_gc": calculate_gc_content(clean_ref),
                "mutated_gc": calculate_gc_content(clean_ref),
                "codon_info": codon_info,
                "kmer_perturbation": 0.0,
                "flanking_window_wt": clean_ref[max(0, idx - 10) : min(seq_len, idx + 11)],
                "flanking_window_mut": clean_ref[max(0, idx - 10) : min(seq_len, idx + 11)],
                "scored_window_start": max(0, min(idx - 149, seq_len - 300)) + 1,
                "scored_window_end": min(seq_len, max(0, min(idx - 149, seq_len - 300)) + 300),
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
        kmer_cosine_sim = float(
            np.dot(vec_ref, vec_mut) / (np.linalg.norm(vec_ref) * np.linalg.norm(vec_mut) + 1e-8)
        )
        kmer_dist = round(1.0 - kmer_cosine_sim, 4)

        # Model score via Siamese CNN
        start = max(0, min(idx - 149, seq_len - 300))
        end = min(seq_len, start + 300)
        enc_ref = torch.tensor(
            one_hot_encode(clean_ref[start:end], max_length=300, channel_first=True),
            dtype=torch.float32,
        ).unsqueeze(0)
        enc_mut = torch.tensor(
            one_hot_encode(mutated_seq[start:end], max_length=300, channel_first=True),
            dtype=torch.float32,
        ).unsqueeze(0)

        with torch.no_grad():
            raw_score = float(self.model(enc_ref, enc_mut).item())

        # This is an exploratory scoring formula, with a separate sequence-only path.
        grantham = (codon_info or {}).get("grantham_score")
        var_type = (codon_info or {}).get("variant_type", "")
        score_method = "sequence_comparison_v1"

        if var_type == "Synonymous (Silent)":
            adjusted_score = round(min(0.25, (raw_score * 0.3) + kmer_dist), 3)
            score_method = "coding_comparison_v1"
        elif var_type in ("Nonsense (Stop-Gained)", "Stop-Lost"):
            adjusted_score = round(max(0.85, (raw_score * 0.5) + 0.5), 3)
            score_method = "coding_comparison_v1"
        elif var_type == "Missense" and grantham is not None:
            combined_raw = raw_score * 0.45 + min(1.0, grantham / 180.0) * 0.35 + kmer_dist * 2.0
            adjusted_score = round(min(1.0, combined_raw), 3)
            score_method = "coding_comparison_v1"
        else:
            adjusted_score = round(min(1.0, max(0.0, raw_score * 0.45 + kmer_dist * 2.0)), 3)

        return {
            "position": position_1based,
            "reference_base": ref_base,
            "alternate_base": alt,
            "pathogenicity_score": adjusted_score,
            "comparison_score": adjusted_score,
            "score_method": score_method,
            "raw_model_score": raw_score,
            "verdict": "Exploratory sequence comparison",
            "is_harmful": None,
            "delta_gc": delta_gc,
            "original_gc": orig_gc,
            "mutated_gc": mut_gc,
            "kmer_perturbation": kmer_dist,
            "flanking_window_wt": clean_ref[max(0, idx - 10) : min(seq_len, idx + 11)],
            "flanking_window_mut": mutated_seq[max(0, idx - 10) : min(seq_len, idx + 11)],
            "codon_info": codon_info,
            "scored_window_start": start + 1,
            "scored_window_end": end,
        }

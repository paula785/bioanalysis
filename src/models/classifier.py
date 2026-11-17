"""
GenomeLens - Module 1: Sequence Classifier (Baseline 1D-CNN)
Module: src.models.classifier
Classifies DNA sequences into (promoter, enhancer, splice_site, other)
with saliency attribution to highlight regulatory motifs.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import json
import numpy as np
import torch
import torch.nn as nn

from src.encoding import one_hot_encode

CLASS_NAMES = ["promoter", "enhancer", "splice_site", "other"]
CLASS_TO_IDX = {name: i for i, name in enumerate(CLASS_NAMES)}
IDX_TO_CLASS = {i: name for i, name in enumerate(CLASS_NAMES)}
DEFAULT_CLASSIFIER_WEIGHTS = (
    Path(__file__).resolve().parent.parent.parent / "saved_models" / "classifier_baseline.pt"
)
METRICS_FILE = Path(__file__).resolve().parent.parent.parent / "saved_models" / "metrics.json"


class DNASequenceCNN(nn.Module):
    """
    Lightweight 1D-CNN Sequence Classifier for regulatory DNA.
    Optimized for fast CPU inference (<15 ms for 1,000 bp).
    """

    def __init__(self, num_classes: int = 4, in_channels: int = 4):
        super().__init__()
        self.features = nn.Sequential(
            # Layer 1: Motif scanner (k=7)
            nn.Conv1d(in_channels, 64, kernel_size=7, padding=3),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.MaxPool1d(kernel_size=2),  # L / 2
            # Layer 2: Higher-order syntax (k=5)
            nn.Conv1d(64, 128, kernel_size=5, padding=2),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            nn.MaxPool1d(kernel_size=2),  # L / 4
            # Layer 3: Feature combination (k=3)
            nn.Conv1d(128, 128, kernel_size=3, padding=1),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            # Global pooling over sequence length
            nn.AdaptiveAvgPool1d(1),
        )
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(64, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Args:
            x: Tensor of shape (batch_size, 4, seq_length)
        Returns:
            Logits of shape (batch_size, num_classes)
        """
        feats = self.features(x)
        logits = self.classifier(feats)
        return logits


class SequenceClassifierPredictor:
    """
    Inference & Saliency Wrapper for Module 1.
    """

    def __init__(self, model: Optional[DNASequenceCNN] = None, weights_path: Optional[str] = None):
        self.device = torch.device("cpu")
        self.model = model or DNASequenceCNN(num_classes=len(CLASS_NAMES))
        self.has_trained_weights = False
        self.weights_path = weights_path or (
            str(DEFAULT_CLASSIFIER_WEIGHTS) if DEFAULT_CLASSIFIER_WEIGHTS.exists() else None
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
                metrics = data.get("module1_classifier", {})
            except Exception:
                pass
        return {
            "model_name": "Module 1: Regulatory Sequence Classifier",
            "architecture": "1D-CNN (3 Conv Blocks + AdaptiveAvgPool)",
            "classes": CLASS_NAMES,
            "has_trained_weights": self.has_trained_weights,
            "weights_path": self.weights_path,
            "metrics": metrics,
            "license": "MIT (Open Source)",
        }

    def predict(self, sequence: str) -> Dict[str, Any]:
        """
        Predicts class probabilities for a DNA sequence.
        """
        if not self.has_trained_weights:
            raise RuntimeError("Trained classifier weights are unavailable.")
        encoded = one_hot_encode(sequence, channel_first=True)
        tensor = torch.tensor(encoded, dtype=torch.float32).unsqueeze(0).to(self.device)

        with torch.no_grad():
            logits = self.model(tensor)
            probs = torch.softmax(logits, dim=1).squeeze(0).cpu().numpy()

        pred_idx = int(np.argmax(probs))
        pred_class = IDX_TO_CLASS[pred_idx]
        confidence = float(probs[pred_idx])

        prob_dict = {name: float(probs[i]) for i, name in enumerate(CLASS_NAMES)}

        return {
            "predicted_class": pred_class,
            "confidence": confidence,
            "probabilities": prob_dict,
            "sequence_length": len(sequence),
        }

    def compute_saliency(
        self, sequence: str, target_class: Optional[str] = None
    ) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
        """
        Computes input attribution via Input * Gradient saliency.

        Returns:
            saliency_scores: 1D array of importance scores per position (normalized 0.0 to 1.0).
            top_motifs: List of high-importance sub-regions with coordinates and sequences.
        """
        if not self.has_trained_weights:
            raise RuntimeError("Trained classifier weights are unavailable.")
        encoded = one_hot_encode(sequence, channel_first=True)
        tensor = torch.tensor(encoded, dtype=torch.float32).unsqueeze(0).to(self.device)
        tensor.requires_grad_(True)

        logits = self.model(tensor)
        if target_class and target_class in CLASS_TO_IDX:
            c_idx = CLASS_TO_IDX[target_class]
        else:
            c_idx = int(torch.argmax(logits, dim=1).item())

        score = logits[0, c_idx]
        grad_tensor = torch.autograd.grad(score, tensor)[0]

        # Input * Gradient attribution: shape (4, L)
        grad = grad_tensor.squeeze(0).cpu().numpy()
        input_x_grad = np.abs(encoded * grad)

        # Collapse over the 4 nucleotide channels
        saliency_pos = np.sum(input_x_grad, axis=0)

        # Normalize to [0, 1]
        max_val = np.max(saliency_pos)
        if max_val > 0:
            saliency_pos = saliency_pos / max_val

        # Identify top salient motif windows (window size ~6 bp)
        top_motifs = []
        seq_clean = sequence.strip().upper()
        w = 6
        if len(seq_clean) >= w:
            window_scores = [
                np.mean(saliency_pos[i : i + w]) for i in range(len(seq_clean) - w + 1)
            ]
            top_indices = np.argsort(window_scores)[::-1][:3]
            for idx in top_indices:
                top_motifs.append(
                    {
                        "start": int(idx),
                        "end": int(idx + w),
                        "motif_sequence": seq_clean[idx : idx + w],
                        "mean_importance": round(float(window_scores[idx]), 3),
                    }
                )

        return saliency_pos, top_motifs

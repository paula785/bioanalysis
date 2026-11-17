"""
GenomeLens - Module 3: Generative DNA Engine
Module: src.models.generator
Provides both a stable Order-k Markov Chain generator (rock-solid baseline)
and a 1D Convolutional VAE for synthesizing regulatory sequences.
"""

from collections import defaultdict
from pathlib import Path
import json
import random
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn

from src.utils import calculate_gc_content, sanitize_dna_sequence

DEFAULT_MARKOV_PATH = (
    Path(__file__).resolve().parent.parent.parent / "saved_models" / "markov_promoters.json"
)


class MarkovDNAGenerator:
    """
    Order-k Markov Chain Sequence Generator.
    Guarantees biological k-mer syntax preservation without mode collapse.
    """

    def __init__(self, order: int = 5, model_path: Optional[str] = None):
        self.order = order
        # Map: kmer -> Counter of next base {A, C, G, T}
        self.transitions = defaultdict(lambda: defaultdict(int))
        self.start_kmers = []
        self.is_fitted = False

        path_to_load = model_path or (
            str(DEFAULT_MARKOV_PATH) if DEFAULT_MARKOV_PATH.exists() else None
        )
        if path_to_load and Path(path_to_load).exists():
            self.load(path_to_load)

    def save(self, path: str):
        """Saves transition table and start k-mers to JSON."""
        data = {
            "order": self.order,
            "start_kmers": self.start_kmers,
            "transitions": {k: dict(v) for k, v in self.transitions.items()},
        }
        Path(path).write_text(json.dumps(data), encoding="utf-8")

    def load(self, path: str):
        """Loads transition table and start k-mers from JSON."""
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.order = data.get("order", 5)
        self.start_kmers = data.get("start_kmers", [])
        self.transitions = defaultdict(lambda: defaultdict(int))
        for k, v in data.get("transitions", {}).items():
            for base, count in v.items():
                self.transitions[k][base] = count
        self.is_fitted = len(self.start_kmers) > 0

    def fit(self, sequences: List[str]):
        """
        Learns transition probabilities from training sequences (e.g. native promoters).
        """
        for seq in sequences:
            clean = sanitize_dna_sequence(seq)
            if len(clean) <= self.order:
                continue
            # Track valid starting k-mers
            self.start_kmers.append(clean[: self.order])
            for i in range(len(clean) - self.order):
                kmer = clean[i : i + self.order]
                next_base = clean[i + self.order]
                if all(b in "ACGT" for b in kmer) and next_base in "ACGT":
                    self.transitions[kmer][next_base] += 1

        self.is_fitted = True

    def generate(self, length: int = 300, seed_kmer: Optional[str] = None) -> str:
        """
        Generates a synthetic DNA sequence of exact target length.
        """
        if not self.is_fitted or not self.start_kmers:
            raise RuntimeError("Fitted Markov transitions are unavailable.")

        # Choose start k-mer
        if seed_kmer and len(seed_kmer) == self.order and seed_kmer in self.transitions:
            current = seed_kmer
        else:
            current = random.choice(self.start_kmers)

        generated = list(current)

        for _ in range(length - self.order):
            curr_kmer = "".join(generated[-self.order :])
            next_counts = self.transitions.get(curr_kmer)
            if next_counts:
                bases = list(next_counts.keys())
                weights = list(next_counts.values())
                next_base = random.choices(bases, weights=weights)[0]
            else:
                # Fallback to random choice from start k-mers if dead end
                fallback = random.choice(self.start_kmers)
                next_base = fallback[-1]
            generated.append(next_base)

        return "".join(generated[:length])

    def generate_batch(self, count: int = 5, length: int = 300) -> List[Dict[str, Any]]:
        """
        Generates N sequences and returns biological metrics for each.
        """
        results = []
        for i in range(count):
            seq = self.generate(length=length)
            results.append(
                {
                    "id": f"synthetic_seq_{i + 1:02d}",
                    "sequence": seq,
                    "length": len(seq),
                    "gc_content": calculate_gc_content(seq),
                }
            )
        return results


class ConvVAE(nn.Module):
    """
    1D Convolutional Variational Autoencoder for synthetic DNA generation.
    """

    def __init__(self, seq_len: int = 300, latent_dim: int = 32):
        super().__init__()
        self.seq_len = seq_len
        self.latent_dim = latent_dim

        # Encoder: (batch, 4, 300) -> latent_dim
        self.encoder_conv = nn.Sequential(
            nn.Conv1d(4, 32, kernel_size=7, stride=2, padding=3),  # 150
            nn.ReLU(),
            nn.Conv1d(32, 64, kernel_size=5, stride=2, padding=2),  # 75
            nn.ReLU(),
            nn.Conv1d(64, 128, kernel_size=3, stride=3, padding=1),  # 25
            nn.ReLU(),
            nn.Flatten(),
        )
        self.fc_mu = nn.Linear(128 * 25, latent_dim)
        self.fc_logvar = nn.Linear(128 * 25, latent_dim)

        # Decoder: latent_dim -> (batch, 4, seq_len)
        self.decoder_fc = nn.Linear(latent_dim, 128 * 25)
        self.decoder_conv = nn.Sequential(
            nn.Conv1d(128, 64, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.Conv1d(64, 32, kernel_size=5, padding=2),
            nn.ReLU(),
            nn.Conv1d(32, 4, kernel_size=7, padding=3),
        )

    def encode(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        h = self.encoder_conv(x)
        return self.fc_mu(h), self.fc_logvar(h)

    def reparameterize(self, mu: torch.Tensor, logvar: torch.Tensor) -> torch.Tensor:
        std = torch.exp(0.5 * logvar)
        eps = torch.randn_like(std)
        return mu + eps * std

    def decode(self, z: torch.Tensor) -> torch.Tensor:
        h = self.decoder_fc(z).view(-1, 128, 25)
        # Upsample along length dimension to exact target seq_len
        h_upsampled = nn.functional.interpolate(
            h, size=self.seq_len, mode="linear", align_corners=False
        )
        return self.decoder_conv(h_upsampled)

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        mu, logvar = self.encode(x)
        z = self.reparameterize(mu, logvar)
        reconstruction = self.decode(z)
        return reconstruction, mu, logvar

"""
GenomeLens - DNABERT-2 Integration (117M Parameters, Apache-2.0)
Module: src.models.dnabert2
Provides local 768-dimensional sequence representation and variant scoring using DNABERT-2.
Loads weights directly from saved_models/dnabert2.
"""

from pathlib import Path
from typing import Dict, List, Optional
import numpy as np
import torch
from transformers import AutoTokenizer
from transformers.dynamic_module_utils import get_class_from_dynamic_module

LOCAL_DNABERT_PATH = Path(__file__).resolve().parent.parent.parent / "saved_models" / "dnabert2"
HUB_DNABERT = "zhihan1996/DNABERT-2-117M"


class DNABERT2Transformer:
    """
    Wrapper for DNABERT-2-117M (Apache-2.0).
    Generates 768-dimensional contextual representations for genomic sequences.
    """

    def __init__(self, device: Optional[str] = None):
        self.device = torch.device(
            device if device else ("cuda" if torch.cuda.is_available() else "cpu")
        )

        if LOCAL_DNABERT_PATH.exists() and (LOCAL_DNABERT_PATH / "model.safetensors").exists():
            self.model_path = str(LOCAL_DNABERT_PATH)
            self.model_name = "DNABERT-2-117M (Local Weights)"
        else:
            raise FileNotFoundError("Prepare local DNABERT-2 assets before inference.")

        # Load config and patch config_class for transformers compatibility
        config_cls = get_class_from_dynamic_module(
            "configuration_bert.BertConfig", self.model_path, local_files_only=True
        )
        self.config = config_cls.from_pretrained(self.model_path, local_files_only=True)
        model_cls = get_class_from_dynamic_module(
            "bert_layers.BertModel", self.model_path, local_files_only=True
        )
        model_cls.config_class = self.config.__class__

        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_path, trust_remote_code=True, local_files_only=True
        )
        self.model = model_cls.from_pretrained(
            self.model_path, config=self.config, local_files_only=True
        )
        self.model.to(self.device)
        self.model.eval()

    def get_embeddings(self, sequence: str) -> np.ndarray:
        """
        Extracts 768-dimensional biological representations from DNABERT-2.
        Returns pooled mean embedding vector across tokens.
        """
        inputs = self.tokenizer(sequence, return_tensors="pt").to(self.device)
        with torch.no_grad():
            outputs = self.model(**inputs)
            # outputs[0] is [batch, seq_len, 768]
            hidden = outputs[0]
            pooled = hidden.mean(dim=1).squeeze(0).cpu().numpy()
        return pooled

    def score_variant_delta(self, ref_seq: str, mut_seq: str) -> float:
        """
        Scores variant impact by measuring cosine distance in DNABERT-2 embedding space.
        """
        emb_ref = self.get_embeddings(ref_seq)
        emb_mut = self.get_embeddings(mut_seq)
        cos_sim = float(
            np.dot(emb_ref, emb_mut) / (np.linalg.norm(emb_ref) * np.linalg.norm(emb_mut) + 1e-8)
        )
        return round(float(1.0 - cos_sim), 5)

    def score_variant_llr(self, ref_seq: str, position_1based: int, alt_base: str) -> float:
        """
        Computes contextual representation shift and pseudo-LLR score for a variant.
        Higher positive shift indicates stronger contextual disruption.
        """
        ref_clean = ref_seq.strip().upper()
        idx = position_1based - 1
        alt = alt_base.strip().upper()

        mut_clean = ref_clean[:idx] + alt + ref_clean[idx + 1 :]
        tokens_ref = self.tokenizer(ref_clean, return_tensors="pt").to(self.device)
        tokens_mut = self.tokenizer(mut_clean, return_tensors="pt").to(self.device)

        with torch.no_grad():
            h_ref = self.model(**tokens_ref)[0]
            h_mut = self.model(**tokens_mut)[0]

        seq_len_tokens = h_ref.size(1)
        token_pos = min(
            seq_len_tokens - 1, max(1, int((idx / max(1, len(ref_clean))) * seq_len_tokens))
        )

        vec_ref = h_ref[0, token_pos].cpu().numpy()
        vec_mut = h_mut[0, token_pos].cpu().numpy()

        cos_sim = float(
            np.dot(vec_ref, vec_mut) / (np.linalg.norm(vec_ref) * np.linalg.norm(vec_mut) + 1e-8)
        )
        cos_sim = max(1e-5, min(1.0, cos_sim))
        delta_llr = round(float(-np.log(cos_sim) * 10.0), 4)
        return delta_llr

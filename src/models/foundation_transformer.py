"""
GenomeLens - Foundation DNA Model Integration (Nucleotide Transformer v2 50M)
Module: src.models.foundation_transformer
Integrates InstaDeepAI/nucleotide-transformer-v2-50m-multi-species for deep embeddings.
Loads directly from local saved_models/nucleotide_transformer if available.
"""

from pathlib import Path
from typing import Dict, List, Optional
import numpy as np
import torch
from transformers import AutoTokenizer
from transformers.dynamic_module_utils import get_class_from_dynamic_module

LOCAL_PATH = (
    Path(__file__).resolve().parent.parent.parent / "saved_models" / "nucleotide_transformer"
)
FALLBACK_HUB = "InstaDeepAI/nucleotide-transformer-v2-50m-multi-species"


class FoundationDNATransformer:
    """
    Wrapper for InstaDeep's Nucleotide Transformer v2 (50M).
    Generates 512-dimensional representations per token.
    """

    def __init__(self, device: Optional[str] = None):
        self.device = torch.device(
            device if device else ("cuda" if torch.cuda.is_available() else "cpu")
        )

        # Check if local saved weights exist
        if LOCAL_PATH.exists() and (LOCAL_PATH / "model.safetensors").exists():
            self.model_path = str(LOCAL_PATH)
            self.model_name = "nucleotide-transformer-v2-50m (Local Weights)"
        else:
            raise FileNotFoundError("Prepare local Nucleotide Transformer assets before inference.")

        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_path, trust_remote_code=True, local_files_only=True
        )
        config_cls = get_class_from_dynamic_module(
            "esm_config.EsmConfig", self.model_path, local_files_only=True
        )
        config = config_cls.from_pretrained(self.model_path, local_files_only=True)
        model_cls = get_class_from_dynamic_module(
            "modeling_esm.EsmForMaskedLM", self.model_path, local_files_only=True
        )
        model_cls.config_class = config_cls
        self.model = model_cls.from_pretrained(
            self.model_path, config=config, local_files_only=True
        )
        self.model.to(self.device)
        self.model.eval()

    def get_embeddings(self, sequence: str) -> np.ndarray:
        """
        Extracts 512-dimensional biological sequence representations.
        Returns pooled mean embedding vector across sequence tokens.
        """
        inputs = self.tokenizer(sequence, return_tensors="pt").to(self.device)
        with torch.no_grad():
            outputs = self.model(**inputs, output_hidden_states=True)
            # Last hidden layer embeddings: [batch, seq_len, 512]
            hidden = outputs.hidden_states[-1]
            pooled = hidden.mean(dim=1).squeeze(0).cpu().numpy()
        return pooled

    def score_variant_delta(self, ref_seq: str, mut_seq: str) -> float:
        """
        Scores variant impact by combining global pooled cosine distance and
        local mutated-token representation shift in foundation embedding space.
        """
        ref_clean = ref_seq.strip().upper()
        mut_clean = mut_seq.strip().upper()
        in_ref = self.tokenizer(ref_clean, return_tensors="pt").to(self.device)
        in_mut = self.tokenizer(mut_clean, return_tensors="pt").to(self.device)
        with torch.no_grad():
            h_ref = self.model(**in_ref, output_hidden_states=True).hidden_states[-1][0]
            h_mut = self.model(**in_mut, output_hidden_states=True).hidden_states[-1][0]

        emb_ref = h_ref.mean(dim=0).cpu().numpy()
        emb_mut = h_mut.mean(dim=0).cpu().numpy()
        global_cos = float(
            np.dot(emb_ref, emb_mut) / (np.linalg.norm(emb_ref) * np.linalg.norm(emb_mut) + 1e-8)
        )
        global_delta = max(0.0, 1.0 - global_cos)

        ids_ref = in_ref["input_ids"][0]
        ids_mut = in_mut["input_ids"][0]
        min_len = min(len(ids_ref), len(ids_mut))
        diffs = (ids_ref[:min_len] != ids_mut[:min_len]).nonzero(as_tuple=True)[0]
        if len(diffs) > 0:
            t_idx = int(diffs[0].item())
            v_ref = h_ref[t_idx].cpu().numpy()
            v_mut = h_mut[t_idx].cpu().numpy()
            local_cos = float(
                np.dot(v_ref, v_mut) / (np.linalg.norm(v_ref) * np.linalg.norm(v_mut) + 1e-8)
            )
            local_delta = max(0.0, 1.0 - local_cos)
            return round(float(0.5 * global_delta + 0.5 * local_delta), 5)

        return round(float(global_delta), 5)

    def score_variant_llr(self, ref_seq: str, position_1based: int, alt_base: str) -> float:
        """
        Computes zero-shot Masked LM log-likelihood ratio (logP(ref) - logP(alt))
        at the mutated k-mer token using EsmForMaskedLM.
        """
        ref_clean = ref_seq.strip().upper()
        idx = position_1based - 1
        mut_clean = ref_clean[:idx] + alt_base.strip().upper() + ref_clean[idx + 1 :]
        ids_ref = self.tokenizer(ref_clean, return_tensors="pt")["input_ids"].to(self.device)
        ids_mut = self.tokenizer(mut_clean, return_tensors="pt")["input_ids"].to(self.device)
        min_len = min(ids_ref.size(1), ids_mut.size(1))
        diffs = (ids_ref[0, :min_len] != ids_mut[0, :min_len]).nonzero(as_tuple=True)[0]
        if len(diffs) == 0:
            return 0.0
        t_idx = int(diffs[0].item())
        ref_tok = int(ids_ref[0, t_idx].item())
        mut_tok = int(ids_mut[0, t_idx].item())
        masked = ids_ref.clone()
        masked[0, t_idx] = self.tokenizer.mask_token_id
        with torch.no_grad():
            logits = self.model(input_ids=masked).logits[0, t_idx]
            log_probs = torch.log_softmax(logits, dim=-1)
        return round(float(log_probs[ref_tok].item() - log_probs[mut_tok].item()), 4)

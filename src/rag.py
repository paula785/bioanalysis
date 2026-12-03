"""Local, offline-first genomics RAG retriever over GenomeLens assets and reference corpus."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

from server.config import ROOT
from src.knowledge_base import DISEASE_KNOWLEDGE_BASE, get_full_gene_examples
from src.motifs import JASPAR_MOTIF_DATABASE

_HTML_BR = re.compile(r"<br\s*/?>", re.IGNORECASE)
_HTML_TAG = re.compile(r"<[^>]+>")
_WHITESPACE = re.compile(r"[ \t\r\f\v]+")
_MULTI_NL = re.compile(r"\n{3,}")
_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.\-()/']{1,}")


def strip_html(text: str) -> str:
    """Convert inline HTML breaks/tags from knowledge dossiers into clean plain text."""
    if not text:
        return ""
    cleaned = _HTML_BR.sub("\n", text)
    cleaned = _HTML_TAG.sub("", cleaned)
    cleaned = _WHITESPACE.sub(" ", cleaned)
    cleaned = "\n".join(line.strip() for line in cleaned.splitlines())
    return _MULTI_NL.sub("\n\n", cleaned).strip()


def _truncate_snippet(text: str, limit: int = 280) -> str:
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    clipped = compact[: limit - 1].rsplit(" ", 1)[0].rstrip(".,;:")
    return f"{clipped}…"


@dataclass(frozen=True)
class RagDocument:
    id: str
    title: str
    category: str
    source: str
    content: str
    keywords: tuple[str, ...]


def _load_disease_documents() -> List[RagDocument]:
    docs: List[RagDocument] = []
    for key, entry in DISEASE_KNOWLEDGE_BASE.items():
        title = str(entry.get("title", key))
        gene = str(entry.get("gene", ""))
        locus = str(entry.get("locus", ""))
        omim = str(entry.get("omim", ""))
        inheritance = str(entry.get("inheritance", ""))
        key_variant = str(entry.get("key_variant", ""))
        parts = [
            f"Condition: {title}.",
            f"Gene: {gene}. Locus: {locus}. Reference: {omim}. Inheritance: {inheritance}.",
            f"Key variant: {key_variant}.",
            f"Pathophysiology: {strip_html(str(entry.get('pathophysiology', '')))}",
            f"Clinical manifestations: {strip_html(str(entry.get('manifestations', '')))}",
            f"Therapeutic approaches: {strip_html(str(entry.get('therapeutics', '')))}",
        ]
        if entry.get("uniprot_id"):
            parts.append(
                f"Protein structure: UniProt {entry['uniprot_id']}, AlphaFold {entry.get('alphafold_id', '')}, highlight {entry.get('highlight_label', '')}."
            )
        keywords = tuple(
            kw
            for kw in (
                key,
                gene.split()[0] if gene else "",
                locus,
                str(entry.get("uniprot_id", "")),
                "disease",
            )
            if kw
        )
        docs.append(
            RagDocument(
                id=f"disease:{key}",
                title=title,
                category="Disease Dossier",
                source=f"GenomeLens Knowledge Base ({omim or key})",
                content=" ".join(parts),
                keywords=keywords,
            )
        )
    return docs


def _load_gene_documents() -> List[RagDocument]:
    docs: List[RagDocument] = []
    for symbol, gene in get_full_gene_examples().items():
        features_desc = "; ".join(
            f"{f['name']} ({f['type']}, {f['start']}-{f['end']} bp): {f['desc']}"
            for f in gene.get("features", [])
        )
        content = (
            f"{gene['symbol']} ({gene['name']}) in {gene['organism']}, chromosome {gene['chromosome']} "
            f"({gene['coordinates']}), illustrative sequence length {gene['total_len']} bp. "
            f"Key highlight locus: pos {gene.get('highlight_pos')} - {gene.get('highlight_label')}. "
            f"Annotated regions: {features_desc}. "
            "Note: GenomeLens gene catalog loci are illustrative reference sequences."
        )
        docs.append(
            RagDocument(
                id=f"gene:{symbol}",
                title=f"{symbol} — {gene['name']}",
                category="Gene Catalog",
                source=f"GenomeLens Gene Explorer ({gene['chromosome']})",
                content=content,
                keywords=(symbol, gene["name"], gene["chromosome"], gene.get("disease_key", "")),
            )
        )
    return docs


def _load_motif_documents() -> List[RagDocument]:
    docs: List[RagDocument] = []
    for matrix_id, motif in JASPAR_MOTIF_DATABASE.items():
        tf_name = str(motif.get("tf_name", matrix_id))
        family = str(motif.get("family", ""))
        role = str(motif.get("role", ""))
        consensus = str(motif.get("consensus", ""))
        length = motif.get("length", len(consensus))
        content = (
            f"JASPAR 2024 Motif {matrix_id} for transcription factor {tf_name} ({family}). "
            f"Consensus sequence: {consensus} ({length} bp). Biological role: {role}."
        )
        docs.append(
            RagDocument(
                id=f"motif:{matrix_id}",
                title=f"JASPAR {matrix_id}: {tf_name} ({consensus})",
                category="TF Motif",
                source=f"JASPAR 2024 CORE ({matrix_id})",
                content=content,
                keywords=(matrix_id, tf_name, consensus, family, "motif", "PWM"),
            )
        )
    return docs


def _load_amr_documents(root: Path) -> List[RagDocument]:
    path = root / "data/processed/amr_reference_core.json"
    if not path.is_file():
        return []
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    docs: List[RagDocument] = []
    for item in items:
        gene_id = str(item.get("id", ""))
        symbol = str(item.get("gene_symbol", gene_id))
        drug_class = str(item.get("drug_class", ""))
        mechanism = str(item.get("mechanism", ""))
        organism = str(item.get("organism", ""))
        seq_len = len(str(item.get("sequence", "")))
        content = (
            f"AMR reference gene {symbol} (id: {gene_id}, {seq_len} bp). "
            f"Confers resistance to {drug_class}. Mechanism: {mechanism}. "
            f"Common host organisms: {organism}."
        )
        docs.append(
            RagDocument(
                id=f"amr:{gene_id}",
                title=f"AMR Gene {symbol} ({drug_class.split('(')[0].strip()})",
                category="AMR Reference",
                source="NCBI AMRFinderPlus / CARD Core Reference",
                content=content,
                keywords=(gene_id, symbol, drug_class, mechanism, "AMR", "resistance"),
            )
        )
    return docs


def _load_curated_corpus(root: Path) -> List[RagDocument]:
    path = root / "data/knowledge/genomics_reference.json"
    if not path.is_file():
        return []
    try:
        entries = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    docs: List[RagDocument] = []
    for entry in entries:
        docs.append(
            RagDocument(
                id=f"science:{entry['id']}",
                title=str(entry["title"]),
                category=str(entry.get("category", "Genomics Reference")),
                source=str(entry.get("source", "GenomeLens Reference Corpus")),
                content=str(entry["content"]),
                keywords=tuple(str(k) for k in entry.get("keywords", [])),
            )
        )
    return docs


def _load_evaluation_docs(root: Path) -> List[RagDocument]:
    path = root / "docs/evaluation.md"
    if not path.is_file():
        return []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return []
    docs: List[RagDocument] = []
    current_title = "GenomeLens Evaluation Overview"
    buffer: List[str] = []
    idx = 0

    def flush():
        nonlocal idx
        body = "\n".join(buffer).strip()
        if len(body) >= 120:
            idx += 1
            docs.append(
                RagDocument(
                    id=f"docs:eval_{idx}",
                    title=current_title,
                    category="Evaluation & Methods",
                    source="docs/evaluation.md",
                    content=body,
                    keywords=("evaluation", "benchmark", "metrics", "GenomeLens"),
                )
            )

    for line in text.splitlines():
        if line.startswith("## ") or line.startswith("### "):
            flush()
            current_title = line.lstrip("#").strip()
            buffer = []
        else:
            buffer.append(line)
    flush()
    return docs


class GenomicsKnowledgeBase:
    """Lazy TF-IDF + biological entity-boosted retriever for GenomeLens scientific RAG."""

    def __init__(self, root: Path = ROOT):
        self.root = root
        self._docs: Optional[List[RagDocument]] = None
        self._vectorizer: Optional[TfidfVectorizer] = None
        self._matrix = None

    def _ensure_index(self) -> None:
        if self._docs is not None:
            return
        docs: List[RagDocument] = []
        docs.extend(_load_disease_documents())
        docs.extend(_load_gene_documents())
        docs.extend(_load_motif_documents())
        docs.extend(_load_amr_documents(self.root))
        docs.extend(_load_curated_corpus(self.root))
        docs.extend(_load_evaluation_docs(self.root))
        self._docs = docs
        if docs:
            corpus = [
                f"{d.title}\n{' '.join(d.keywords)}\n{d.category}\n{d.content}" for d in docs
            ]
            self._vectorizer = TfidfVectorizer(
                ngram_range=(1, 2),
                stop_words="english",
                sublinear_tf=True,
                max_features=8000,
            )
            self._matrix = self._vectorizer.fit_transform(corpus)

    @property
    def document_count(self) -> int:
        self._ensure_index()
        return len(self._docs or [])

    def retrieve_with_content(
        self,
        query: str,
        context_hints: Optional[List[str]] = None,
        top_k: int = 4,
        min_score: float = 0.06,
    ) -> List[Dict[str, Any]]:
        """Retrieve top-K relevant passages with both short citation snippet and full content."""
        self._ensure_index()
        if not self._docs or self._vectorizer is None or self._matrix is None:
            return []

        cleaned_query = (query or "").strip()
        hints_text = " ".join(h for h in (context_hints or []) if h).strip()
        combined_query = f"{cleaned_query} {hints_text}".strip()
        if not combined_query:
            return []

        query_vec = self._vectorizer.transform([combined_query])
        similarities = linear_kernel(query_vec, self._matrix).ravel()

        # Boost exact biological identifiers (genes, motifs, rsIDs, AMR symbols)
        query_tokens = {
            tok.lower()
            for tok in _TOKEN_RE.findall(f"{cleaned_query} {hints_text}")
            if len(tok) >= 2
        }
        boosts = np.zeros(len(self._docs), dtype=np.float64)
        for i, doc in enumerate(self._docs):
            doc_keywords = {kw.lower() for kw in doc.keywords if kw}
            title_tokens = {tok.lower() for tok in _TOKEN_RE.findall(doc.title)}
            matched = query_tokens & (doc_keywords | title_tokens)
            # Filter out generic words from exact symbol boosting
            specific_matches = [
                m
                for m in matched
                if m not in {"gene", "dna", "rna", "sequence", "model", "human", "variant", "disease"}
            ]
            if specific_matches:
                boosts[i] = min(0.45, 0.18 * len(specific_matches))

        scores = similarities + boosts
        ranked_indices = np.argsort(scores)[::-1]
        results: List[Dict[str, Any]] = []
        for idx in ranked_indices:
            raw_score = float(scores[idx])
            if raw_score < min_score:
                continue
            doc = self._docs[int(idx)]
            results.append(
                {
                    "id": doc.id,
                    "title": doc.title,
                    "category": doc.category,
                    "source": doc.source,
                    "snippet": _truncate_snippet(doc.content),
                    "content": doc.content,
                    "score": round(min(1.0, raw_score), 4),
                }
            )
            if len(results) >= top_k:
                break
        return results

    def retrieve(
        self,
        query: str,
        context_hints: Optional[List[str]] = None,
        top_k: int = 4,
        min_score: float = 0.06,
    ) -> List[Dict[str, Any]]:
        """Public citation view without internal full-content field."""
        hits = self.retrieve_with_content(
            query=query, context_hints=context_hints, top_k=top_k, min_score=min_score
        )
        return [{k: v for k, v in hit.items() if k != "content"} for hit in hits]

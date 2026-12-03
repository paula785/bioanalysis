"""Offline unit and FastAPI endpoint tests for local genomics RAG and AI chat."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
import requests

from server.config import ROOT
from src.rag import GenomicsKnowledgeBase, strip_html


def test_strip_html_cleans_dossiers():
    raw = "• <b>Beta-lactamase</b>: hydrolyzes penicillins.<br/>• Second line."
    cleaned = strip_html(raw)
    assert "<" not in cleaned
    assert "Beta-lactamase" in cleaned
    assert "Second line." in cleaned


@pytest.mark.parametrize(
    ("query", "expected_prefix"),
    [
        ("sickle cell HBB Glu6Val hemoglobin", "disease:sickle_cell"),
        ("TATA box TBP promoter initiation", "motif:MA0108.2"),
        ("mecA PBP2a MRSA methicillin resistance", "amr:mecA"),
        ("VCF 4.x CHROM POS reference mapping", "science:ref_vcf_specification"),
    ],
)
def test_rag_retrieval_precision(query, expected_prefix):
    kb = GenomicsKnowledgeBase(root=ROOT)
    assert kb.document_count >= 35
    results = kb.retrieve(query, top_k=3)
    assert results, f"Expected RAG results for {query!r}"
    assert any(r["id"] == expected_prefix for r in results), (
        f"Expected {expected_prefix} in top 3 for {query!r}, got {[r['id'] for r in results]}"
    )
    for item in results:
        assert "<br" not in item["snippet"].lower()
        assert "<b>" not in item["snippet"].lower()


def test_chat_status_without_and_with_key(client, monkeypatch):
    monkeypatch.setenv("GENOMELENS_AI_API_KEY", "")
    res = client.get("/api/chat/status")
    assert res.status_code == 200
    body = res.json()
    assert body["configured"] is False
    assert body["rag_documents"] >= 35

    monkeypatch.setenv("GENOMELENS_AI_API_KEY", "test-key")
    monkeypatch.setenv("GENOMELENS_AI_MODEL", "gemini-3.5-flash-lite")
    res2 = client.get("/api/chat/status")
    assert res2.status_code == 200
    assert res2.json()["configured"] is True
    assert res2.json()["model"] == "gemini-3.5-flash-lite"


def test_chat_unconfigured_returns_503(client, monkeypatch):
    monkeypatch.setenv("GENOMELENS_AI_API_KEY", "")
    res = client.post(
        "/api/chat",
        json={"messages": [{"role": "user", "content": "What is a TATA box?"}]},
    )
    assert res.status_code == 503
    assert res.json()["code"] == "ai_not_configured"


def test_chat_completion_with_rag_and_context(client, monkeypatch):
    monkeypatch.setenv("GENOMELENS_AI_API_KEY", "test-secret-key")
    monkeypatch.setenv("GENOMELENS_AI_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("GENOMELENS_AI_MODEL", "gemini-3.5-flash-lite")

    captured = {}

    def fake_post(url, headers=None, json=None, timeout=None, **kwargs):
        captured["url"] = url
        captured["json"] = json
        return SimpleNamespace(
            ok=True,
            status_code=200,
            json=lambda: {
                "model": "gemini-3.5-flash-lite",
                "choices": [
                    {
                        "message": {
                            "content": "The HBB c.20A>T variant causes Glu6Val substitution [1]."
                        }
                    }
                ],
            },
        )

    monkeypatch.setattr("server.chat.requests.post", fake_post)

    res = client.post(
        "/api/chat",
        json={
            "messages": [{"role": "user", "content": "Explain my sickle cell HBB variant"}],
            "include_context": True,
            "context": {
                "route": "/analyze/mutation",
                "active_module": "Variant comparison",
                "result_summary": "Pos 20 A>T, p.Glu6Val, comparison_score=0.92",
            },
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert "Glu6Val" in data["reply"]
    assert data["used_context"] is True
    assert len(data["citations"]) >= 1
    system_prompt = captured["json"]["messages"][0]["content"]
    assert "Reference Knowledge Passages (RAG)" in system_prompt
    assert "Active GenomeLens Workspace Context" in system_prompt
    assert "p.Glu6Val" in system_prompt


def test_chat_stream_sse_ordering(client, monkeypatch):
    monkeypatch.setenv("GENOMELENS_AI_API_KEY", "test-secret-key")
    monkeypatch.setenv("GENOMELENS_AI_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("GENOMELENS_AI_MODEL", "gemini-3.5-flash-lite")

    sse_lines = [
        'data: {"choices":[{"delta":{"content":"TATA boxes "}}]}',
        'data: {"choices":[{"delta":{"content":"recruit TBP [1]."},"finish_reason":"stop"}]}',
        "data: [DONE]",
    ]

    class FakeStreamResponse:
        ok = True
        status_code = 200

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def iter_lines(self, decode_unicode=True):
            for line in sse_lines:
                yield line

    monkeypatch.setattr("server.chat.requests.post", lambda *args, **kwargs: FakeStreamResponse())

    with client.stream(
        "POST",
        "/api/chat/stream",
        json={
            "messages": [{"role": "user", "content": "How does a TATA box work?"}],
            "include_context": False,
        },
    ) as res:
        assert res.status_code == 200
        body = "".join(res.iter_text())

    assert "event: meta" in body
    assert "event: delta" in body
    assert "TATA boxes " in body
    assert "recruit TBP [1]." in body
    assert "event: done" in body

    meta_line = next(
        line[5:].strip()
        for line in body.splitlines()
        if line.startswith("data:") and "citations" in line
    )
    meta = json.loads(meta_line)
    assert meta["used_context"] is False
    assert len(meta["citations"]) >= 1


def test_chat_upstream_error_mapping(client, monkeypatch):
    monkeypatch.setenv("GENOMELENS_AI_API_KEY", "test-secret-key")
    monkeypatch.setattr(
        "server.chat.requests.post",
        lambda *args, **kwargs: SimpleNamespace(ok=False, status_code=429),
    )
    res = client.post(
        "/api/chat",
        json={"messages": [{"role": "user", "content": "Explain promoters"}]},
    )
    assert res.status_code == 429
    assert res.json()["code"] == "ai_rate_limited"

    def raise_network(*args, **kwargs):
        raise requests.ConnectionError("offline")

    monkeypatch.setattr("server.chat.requests.post", raise_network)
    res2 = client.post(
        "/api/chat",
        json={"messages": [{"role": "user", "content": "Explain promoters"}]},
    )
    assert res2.status_code == 502
    assert res2.json()["code"] == "ai_upstream_error"

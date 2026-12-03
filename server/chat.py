"""RAG-augmented AI assistant service backed by an OpenAI-compatible completions API."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, Iterator, List, Optional, Tuple
from urllib.parse import urlparse

import requests

from server.config import LIMITS, get_ai_config
from server.errors import ApiError
from server.schemas import ChatContext, ChatMessage, ChatRequest
from src.rag import GenomicsKnowledgeBase

_HINT_SYMBOL_RE = re.compile(
    r"\b(?:HBB|TP53|BRCA1|CFTR|APOE|BRAF|TBP|SP1|NF-YA|AP-1|CTCF|RELA|mecA|vanA|mcr-1|"
    r"blaTEM-1|blaKPC-2|blaCTX-M-15|blaNDM-1|tetM|ermB|rs[0-9]+|promoter|enhancer|"
    r"splice_site|splice|mutation|amr|vcf|hyenadna|dnabert|grantham|blosum62)\b",
    re.IGNORECASE,
)


def provider_label(base_url: str) -> str:
    """Return clean hostname for status display without exposing paths or credentials."""
    parsed = urlparse(base_url)
    return parsed.netloc or base_url


def extract_context_hints(context: Optional[ChatContext]) -> List[str]:
    """Pull key biological symbols and module keywords from optional workspace context."""
    if context is None:
        return []
    parts = [
        context.active_module or "",
        context.draft_summary or "",
        context.result_summary or "",
        context.explorer_summary or "",
    ]
    joined = " ".join(p for p in parts if p)
    hints = list(dict.fromkeys(match.group(0) for match in _HINT_SYMBOL_RE.finditer(joined)))
    if context.active_module:
        hints.append(context.active_module)
    return hints[:12]


def build_rag_query(
    messages: List[ChatMessage], context: Optional[ChatContext]
) -> Tuple[str, List[str]]:
    """Build a focused retrieval query from the user's latest turn and workspace hints."""
    user_turns = [m.content.strip() for m in messages if m.role == "user" and m.content.strip()]
    latest = user_turns[-1] if user_turns else ""
    if len(latest) < 35 and len(user_turns) >= 2:
        latest = f"{user_turns[-2]} {latest}"
    hints = extract_context_hints(context)
    return latest, hints


def _format_workspace_context(context: ChatContext) -> str:
    lines: List[str] = []
    if context.route:
        lines.append(f"- Route: {context.route}")
    if context.active_module:
        lines.append(f"- Active tool: {context.active_module}")
    if context.draft_summary:
        lines.append(f"- Current input/settings: {context.draft_summary}")
    if context.result_summary:
        lines.append(f"- Latest analysis result: {context.result_summary}")
    if context.explorer_summary:
        lines.append(f"- Gene Explorer state: {context.explorer_summary}")
    if context.sequence_preview:
        lines.append(f"- Sequence preview: {context.sequence_preview}")
    joined = "\n".join(lines)
    max_chars = LIMITS["chat_context_chars"]
    if len(joined) > max_chars:
        joined = joined[: max_chars - 1] + "…"
    return joined


def build_llm_messages(
    req: ChatRequest, rag_docs: List[Dict[str, Any]]
) -> Tuple[List[Dict[str, str]], bool]:
    """Construct system + RAG + optional workspace context + bounded conversation messages."""
    sections = [
        "You are the GenomeLens 3.1 Research Assistant, an expert computational biology and bioinformatics assistant embedded inside the GenomeLens local genomics studio.",
        "Guidelines:",
        "- Give clear, accurate, concise scientific explanations grounded in the retrieved reference passages and the user's active GenomeLens results when provided.",
        "- When you use facts from the Reference Knowledge Passages below, cite them inline using their bracketed numbers like [1] or [2].",
        "- Be transparent about limitations: GenomeLens baseline models and illustrative loci are exploratory research tools, NOT clinical diagnostics. Never give medical advice or clinical diagnoses.",
        "- Use clean Markdown (short headings, bullet points, and fenced code blocks for DNA/protein sequences or coordinates when helpful).",
    ]

    if rag_docs:
        sections.append("\n## Reference Knowledge Passages (RAG)")
        for idx, doc in enumerate(rag_docs, start=1):
            sections.append(
                f"[{idx}] {doc['title']} ({doc['category']} — {doc['source']}):\n{doc['content']}"
            )

    used_context = False
    if req.include_context and req.context is not None:
        ctx_block = _format_workspace_context(req.context)
        if ctx_block:
            used_context = True
            sections.append(f"\n## Active GenomeLens Workspace Context\n{ctx_block}")

    system_prompt = "\n".join(sections)
    llm_messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for msg in req.messages[-16:]:
        llm_messages.append({"role": msg.role, "content": msg.content})
    return llm_messages, used_context


def _to_public_citations(rag_docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [{k: v for k, v in doc.items() if k != "content"} for doc in rag_docs]


def _map_http_error(status_code: int) -> ApiError:
    if status_code in (401, 403):
        return ApiError(
            "ai_auth_error",
            "AI provider rejected the configured API key. Check GENOMELENS_AI_API_KEY in .env.",
            502,
        )
    if status_code == 429:
        return ApiError(
            "ai_rate_limited",
            "AI provider rate limit or quota reached. Wait a moment and retry.",
            429,
        )
    return ApiError(
        "ai_upstream_error",
        f"AI provider returned an unexpected error (HTTP {status_code}).",
        502,
    )


def _require_ai_config() -> dict:
    cfg = get_ai_config()
    if not cfg["api_key"]:
        raise ApiError(
            "ai_not_configured",
            "AI assistant is not configured. Set GENOMELENS_AI_API_KEY in .env and retry.",
            503,
        )
    return cfg


def complete_chat(req: ChatRequest, rag_kb: GenomicsKnowledgeBase) -> Dict[str, Any]:
    """Run RAG retrieval and synchronous OpenAI-compatible chat completion."""
    cfg = _require_ai_config()
    query, hints = build_rag_query(req.messages, req.context if req.include_context else None)
    rag_docs = rag_kb.retrieve_with_content(query, context_hints=hints, top_k=4)
    llm_messages, used_context = build_llm_messages(req, rag_docs)

    try:
        response = requests.post(
            f"{cfg['base_url']}/chat/completions",
            headers={
                "Authorization": f"Bearer {cfg['api_key']}",
                "Content-Type": "application/json",
            },
            json={
                "model": cfg["model"],
                "messages": llm_messages,
                "temperature": 0.3,
                "max_tokens": 1024,
                "stream": False,
            },
            timeout=(10, cfg["timeout"]),
        )
    except requests.RequestException as exc:
        raise ApiError(
            "ai_upstream_error",
            "Unable to reach the AI provider. Check your network connection and retry.",
            502,
        ) from exc

    if not response.ok:
        raise _map_http_error(response.status_code)

    try:
        payload = response.json()
        choices = payload.get("choices") or []
        content = (choices[0].get("message") or {}).get("content", "") if choices else ""
        used_model = str(payload.get("model") or cfg["model"])
    except (ValueError, IndexError, KeyError, TypeError) as exc:
        raise ApiError(
            "ai_upstream_error",
            "AI provider returned an unreadable response payload.",
            502,
        ) from exc

    if not content:
        raise ApiError("ai_upstream_error", "AI provider returned an empty reply.", 502)

    return {
        "reply": content,
        "model": used_model,
        "citations": _to_public_citations(rag_docs),
        "used_context": used_context,
        "warnings": [
            "AI responses are for exploratory research only; verify biological claims independently."
        ],
        "provenance": f"RAG ({len(rag_docs)} local citations) + {provider_label(cfg['base_url'])}",
    }


def _sse_event(event: str, data: Dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def stream_chat(req: ChatRequest, rag_kb: GenomicsKnowledgeBase) -> Iterator[str]:
    """Prepare RAG context upfront, then return an SSE generator streaming upstream deltas."""
    cfg = _require_ai_config()
    query, hints = build_rag_query(req.messages, req.context if req.include_context else None)
    rag_docs = rag_kb.retrieve_with_content(query, context_hints=hints, top_k=4)
    llm_messages, used_context = build_llm_messages(req, rag_docs)
    citations = _to_public_citations(rag_docs)

    def event_generator() -> Iterator[str]:
        yield _sse_event(
            "meta",
            {
                "model": cfg["model"],
                "citations": citations,
                "used_context": used_context,
            },
        )
        try:
            with requests.post(
                f"{cfg['base_url']}/chat/completions",
                headers={
                    "Authorization": f"Bearer {cfg['api_key']}",
                    "Content-Type": "application/json",
                    "Accept": "text/event-stream",
                },
                json={
                    "model": cfg["model"],
                    "messages": llm_messages,
                    "temperature": 0.3,
                    "max_tokens": 1024,
                    "stream": True,
                },
                stream=True,
                timeout=(10, cfg["timeout"]),
            ) as response:
                if not response.ok:
                    err = _map_http_error(response.status_code)
                    yield _sse_event("error", {"code": err.code, "message": err.detail})
                    return

                finish_reason = "stop"
                for raw_line in response.iter_lines(decode_unicode=True):
                    if not raw_line:
                        continue
                    line = raw_line.strip()
                    if not line.startswith("data:"):
                        continue
                    raw_data = line[5:].strip()
                    if raw_data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(raw_data)
                    except ValueError:
                        continue
                    choices = chunk.get("choices") or []
                    if not choices:
                        continue
                    choice = choices[0]
                    if choice.get("finish_reason"):
                        finish_reason = str(choice["finish_reason"])
                    delta = choice.get("delta") or {}
                    text = delta.get("content")
                    if text:
                        yield _sse_event("delta", {"content": text})

                yield _sse_event("done", {"finish_reason": finish_reason})
        except requests.RequestException:
            yield _sse_event(
                "error",
                {
                    "code": "ai_upstream_error",
                    "message": "Connection to AI provider interrupted. Check your network and retry.",
                },
            )

    return event_generator()

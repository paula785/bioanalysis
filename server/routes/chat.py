"""AI Research Assistant chat status, JSON completion, and SSE streaming endpoints."""

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from server.chat import complete_chat, provider_label, stream_chat
from server.config import get_ai_config
from server.schemas import ChatRequest, ChatResponse, ChatStatusResponse

router = APIRouter(prefix="/api/chat", tags=["AI Assistant"])


@router.get("/status", response_model=ChatStatusResponse)
def chat_status(request: Request):
    cfg = get_ai_config()
    configured = bool(cfg["api_key"])
    rag_count = request.app.state.rag.document_count
    provider = provider_label(cfg["base_url"])
    return {
        "configured": configured,
        "provider": provider,
        "model": cfg["model"],
        "rag_documents": rag_count,
        "message": (
            f"Ready with {cfg['model']} and {rag_count} local genomics RAG passages."
            if configured
            else "AI API key not configured. Add GENOMELENS_AI_API_KEY in .env to enable chat."
        ),
    }


@router.post("", response_model=ChatResponse)
def chat(req: ChatRequest, request: Request):
    return complete_chat(req, request.app.state.rag)


@router.post("/stream")
def chat_stream(req: ChatRequest, request: Request):
    generator = stream_chat(req, request.app.state.rag)
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )

"""
FinSolve Technologies — Chat Routes
=====================================
Handles all chatbot interactions, routed through the RAG pipeline.

Endpoints:
    POST /api/chat/query         → Main chat endpoint (RAG powered)
    GET  /api/chat/history       → Get chat history (in-memory for demo)
    DELETE /api/chat/history     → Clear chat history
    GET  /api/chat/health        → Check ChromaDB + Groq connectivity
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from backend.middleware.rbac import get_current_user, get_user_context
from backend.services.rag    import rag_query, RAGResponse
from backend.services.embeddings import list_available_collections
from config.settings         import settings

router = APIRouter(prefix="/api/chat", tags=["Chat"])

# ── In-memory chat history store (per user) ───────────────────────────────────
# For production: replace with Redis or a database
_chat_histories: dict[str, list[dict]] = defaultdict(list)


# ── Request / Response Schemas ────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message:        str
    session_id:     str | None = None   # Optional — auto-generated if not provided
    include_sources: bool = True


class SourceRef(BaseModel):
    source: str
    dept:   str
    score:  float


class ChatResponse(BaseModel):
    message_id:       str
    session_id:       str
    answer:           str
    sources:          list[SourceRef]
    retrieved_chunks: int
    latency_ms:       float
    model_used:       str
    access_denied:    bool
    timestamp:        str


class HistoryMessage(BaseModel):
    role:      str    # "user" or "assistant"
    content:   str
    timestamp: str


class ChatHistoryResponse(BaseModel):
    session_id: str
    user_id:    str
    messages:   list[HistoryMessage]
    total:      int


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post("/query", response_model=ChatResponse)
def chat_query(
    body:         ChatRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Main RAG chat endpoint.

    - Authenticates the user via JWT
    - Retrieves role-permitted context from ChromaDB
    - Generates a grounded response via Groq LLaMA
    - Returns answer + source citations
    """
    if not body.message.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message cannot be empty.",
        )

    user_ctx   = get_user_context(current_user)
    session_id = body.session_id or f"sess_{current_user['user_id']}_{uuid.uuid4().hex[:8]}"

    # Build chat history for multi-turn context
    history_key  = f"{current_user['user_id']}_{session_id}"
    chat_history = _build_llm_history(history_key)

    # ── Run RAG pipeline ──────────────────────────────────────────────────────
    result: RAGResponse = rag_query(
        query        = body.message.strip(),
        user_id      = user_ctx["user_id"],
        user_name    = user_ctx["user_name"],
        user_role    = user_ctx["user_role"],
        chat_history = chat_history,
        top_k        = 5,
    )

    # ── Store in history ──────────────────────────────────────────────────────
    now = _now()
    _chat_histories[history_key].append({
        "role":      "user",
        "content":   body.message.strip(),
        "timestamp": now,
    })
    _chat_histories[history_key].append({
        "role":      "assistant",
        "content":   result.answer,
        "timestamp": now,
    })

    # Cap history at 50 messages per session
    if len(_chat_histories[history_key]) > 50:
        _chat_histories[history_key] = _chat_histories[history_key][-50:]

    # ── Build response ────────────────────────────────────────────────────────
    sources = (
        [SourceRef(**s) for s in result.sources]
        if body.include_sources else []
    )

    return ChatResponse(
        message_id       = f"msg_{uuid.uuid4().hex[:12]}",
        session_id       = session_id,
        answer           = result.answer,
        sources          = sources,
        retrieved_chunks = result.retrieved_chunks,
        latency_ms       = result.latency_ms,
        model_used       = result.model_used,
        access_denied    = result.access_denied,
        timestamp        = now,
    )


@router.get("/history", response_model=ChatHistoryResponse)
def get_chat_history(
    session_id:   str | None = None,
    current_user: dict       = Depends(get_current_user),
):
    """
    Returns the chat history for the current user's session.
    """
    history_key = (
        f"{current_user['user_id']}_{session_id}"
        if session_id
        else _find_latest_session(current_user["user_id"])
    )

    messages = _chat_histories.get(history_key, [])

    return ChatHistoryResponse(
        session_id = session_id or history_key,
        user_id    = current_user["user_id"],
        messages   = [HistoryMessage(**m) for m in messages],
        total      = len(messages),
    )


@router.delete("/history")
def clear_chat_history(
    session_id:   str | None = None,
    current_user: dict       = Depends(get_current_user),
):
    """
    Clears the chat history for the current user's session.
    """
    if session_id:
        history_key = f"{current_user['user_id']}_{session_id}"
        _chat_histories.pop(history_key, None)
    else:
        # Clear ALL sessions for this user
        keys_to_delete = [
            k for k in _chat_histories
            if k.startswith(current_user["user_id"])
        ]
        for k in keys_to_delete:
            del _chat_histories[k]

    return {"message": "Chat history cleared.", "status": "success"}


@router.get("/health")
def chat_health(current_user: dict = Depends(get_current_user)):
    """
    Health check — verifies ChromaDB collections and Groq config.
    """
    collections = list_available_collections()
    groq_ready  = settings.is_groq_configured

    return {
        "status":           "ok" if (collections and groq_ready) else "degraded",
        "chromadb":         {
            "connected":    bool(collections),
            "collections":  collections,
        },
        "groq": {
            "configured":   groq_ready,
            "model":        settings.groq_model,
        },
        "user": {
            "user_id":      current_user["user_id"],
            "role":         current_user["role"],
            "depts":        current_user["depts"],
        },
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _build_llm_history(history_key: str) -> list[dict]:
    """Convert stored history to LLM message format (last 6 turns = 12 messages)."""
    messages = _chat_histories.get(history_key, [])
    return [
        {"role": m["role"], "content": m["content"]}
        for m in messages[-12:]
    ]


def _find_latest_session(user_id: str) -> str:
    """Find the most recent session key for a user."""
    user_keys = [k for k in _chat_histories if k.startswith(user_id)]
    return user_keys[-1] if user_keys else f"{user_id}_default"


def _now() -> str:
    """Return current UTC timestamp as ISO string."""
    return datetime.now(timezone.utc).isoformat()
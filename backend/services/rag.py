"""
FinSolve Technologies — RAG Orchestration Service
==================================================
The brain of the chatbot. Ties together:
  1. RBAC  → what departments can this user access?
  2. Embeddings → retrieve relevant chunks from ChromaDB
  3. LLM   → generate a grounded, role-aware response

Usage (internal):
    from backend.services.rag import rag_query

    result = rag_query(
        query        = "What is the travel reimbursement policy?",
        user_id      = "emp_123",
        user_name    = "Alice",
        user_role    = "hr",
        chat_history = [...]   # optional
    )
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from backend.services.embeddings import retrieve_chunks, build_context_string
from backend.services.llm        import generate_response, generate_access_denied_response
from config.roles                import ROLE_PERMISSIONS, is_dept_accessible

# ── Response Schema ───────────────────────────────────────────────────────────

@dataclass
class RAGResponse:
    answer:          str
    sources:         list[dict]          = field(default_factory=list)
    retrieved_chunks: int                = 0
    latency_ms:      float               = 0.0
    model_used:      str                 = ""
    access_denied:   bool                = False
    dept_queried:    list[str]           = field(default_factory=list)


# ── Dept Intent Detection ─────────────────────────────────────────────────────

DEPT_KEYWORDS: dict[str, list[str]] = {
    "finance": [
        "budget", "revenue", "expense", "cost", "profit", "loss", "invoice",
        "payment", "salary", "reimbursement", "financial", "cash", "fund",
        "quarter", "annual report", "forecast", "balance sheet",
    ],
    "hr": [
        "leave", "policy", "employee", "onboarding", "offboarding", "payroll",
        "benefits", "performance review", "appraisal", "hiring", "recruitment",
        "attendance", "work from home", "wfh", "holiday", "vacation", "pf",
        "provident fund", "health insurance",
    ],
    "marketing": [
        "campaign", "lead", "customer", "acquisition", "conversion", "brand",
        "social media", "advertisement", "ad spend", "market", "seo", "roi",
        "click", "impression", "funnel", "email campaign", "crm",
    ],
    "engineering": [
        "sprint", "deployment", "bug", "release", "infrastructure", "server",
        "api", "database", "code", "repository", "git", "ci/cd", "pipeline",
        "microservice", "architecture", "uptime", "incident", "on-call",
        "pull request", "pr", "tech debt",
    ],
}


def detect_dept_intent(query: str) -> list[str]:
    """
    Heuristically detect which departments are most relevant to the query.
    Returns a list of dept keys sorted by keyword match count.
    Falls back to empty list (caller will use all allowed depts).
    """
    query_lower = query.lower()
    scores: dict[str, int] = {}

    for dept, keywords in DEPT_KEYWORDS.items():
        count = sum(1 for kw in keywords if kw in query_lower)
        if count > 0:
            scores[dept] = count

    # Sort by relevance score descending
    return sorted(scores, key=scores.get, reverse=True)


# ── Main RAG Pipeline ─────────────────────────────────────────────────────────

def rag_query(
    query:        str,
    user_id:      str,
    user_name:    str,
    user_role:    str,
    chat_history: list[dict] | None = None,
    top_k:        int = 5,
    stream:       bool = False,
) -> RAGResponse:
    """
    Full RAG pipeline: retrieve → filter → generate.

    Args:
        query:        User's natural language question.
        user_id:      User's unique ID (for logging/audit).
        user_name:    Display name.
        user_role:    Role key from config/roles.py.
        chat_history: Prior conversation turns.
        top_k:        Chunks to retrieve per department.
        stream:       Pass to LLM service for streaming.

    Returns:
        RAGResponse dataclass with answer + metadata.
    """
    t_start = time.perf_counter()

    # ── Step 1: Get role permissions ──────────────────────────────────────────
    permissions = ROLE_PERMISSIONS.get(user_role)
    if not permissions:
        return RAGResponse(
            answer="Your role is not recognised. Please contact IT support.",
            access_denied=True,
        )

    allowed_depts: list[str] = permissions["depts"]

    # ── Step 2: Detect query intent & filter to relevant depts ────────────────
    intent_depts = detect_dept_intent(query)

    # Check if query targets a dept the user can't access
    for dept in intent_depts:
        if dept not in allowed_depts and dept != "general":
            # User is asking about a restricted dept
            answer = generate_access_denied_response(user_role, dept)
            return RAGResponse(
                answer=answer,
                access_denied=True,
                latency_ms=_ms(t_start),
            )

    # Narrow retrieval to intent-matched depts (if detected), else use all
    retrieval_depts = (
        [d for d in intent_depts if d in allowed_depts]
        if intent_depts
        else allowed_depts
    )

    # ── Step 3: Retrieve chunks from ChromaDB ─────────────────────────────────
    chunks = retrieve_chunks(
        query=query,
        allowed_depts=retrieval_depts,
        top_k=top_k,
    )

    # ── Step 4: Build context string for LLM ──────────────────────────────────
    context = build_context_string(chunks, max_chunks=8)

    # ── Step 5: Generate LLM response ─────────────────────────────────────────
    answer = generate_response(
        query=query,
        context=context,
        user_name=user_name,
        user_role=user_role,
        accessible_depts=allowed_depts,
        chat_history=chat_history,
        stream=stream,
    )

    # ── Step 6: Build sources list (for frontend citations) ───────────────────
    sources = _deduplicate_sources(chunks)

    return RAGResponse(
        answer=answer,
        sources=sources,
        retrieved_chunks=len(chunks),
        latency_ms=_ms(t_start),
        model_used="groq/llama3-70b-8192",
        access_denied=False,
        dept_queried=retrieval_depts,
    )


# ── Helpers ───────────────────────────────────────────────────────────────────

def _ms(t_start: float) -> float:
    """Return elapsed milliseconds since t_start."""
    return round((time.perf_counter() - t_start) * 1000, 2)


def _deduplicate_sources(chunks: list[dict]) -> list[dict]:
    """
    Collapse chunks into unique source file references for citation display.

    Returns:
        List of { source, dept, relevance_score } dicts.
    """
    seen: dict[str, dict] = {}
    for chunk in chunks:
        key = chunk["source"]
        if key not in seen:
            seen[key] = {
                "source": chunk["source"],
                "dept":   chunk["dept"],
                "score":  round(1 - chunk["distance"], 4),  # Convert distance → similarity
            }
    return list(seen.values())
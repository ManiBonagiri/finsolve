"""
FinSolve Technologies — FastAPI Application Entry Point
=======================================================
Wires together all routes, middleware, and startup checks.

Run with:
    uvicorn backend.main:app --reload --port 8000

Swagger docs:
    http://localhost:8000/docs
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.routes.auth import router as auth_router
from backend.routes.chat import router as chat_router
from backend.services.embeddings import list_available_collections
from config.settings import settings


# ── Lifespan — runs on startup & shutdown ─────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup checks before accepting requests."""

    print("\n" + "=" * 55)
    print(f"   {settings.app_name}  v{settings.app_version}")
    print("=" * 55)

    # Check ChromaDB
    collections = list_available_collections()
    if collections:
        print(f"  ✅ ChromaDB   — {len(collections)} collections: {collections}")
    else:
        print("  ⚠️  ChromaDB   — No collections found! Run ingest.py first.")

    # Check Groq API key
    if settings.is_groq_configured:
        print(f"  ✅ Groq LLM   — Model: {settings.groq_model}")
    else:
        print("  ⚠️  Groq LLM   — GROQ_API_KEY not set in .env!")

    print("=" * 55)
    print(f"  🚀 Docs: http://{settings.app_host}:{settings.app_port}/docs")
    print("=" * 55 + "\n")

    yield  # App runs here

    # Shutdown
    print("\n  FinSolve API shutting down. Goodbye!\n")


# ── App Instance ──────────────────────────────────────────────────────────────

app = FastAPI(
    title       = settings.app_name,
    version     = settings.app_version,
    description = """
## FinSolve RAG Chatbot API

An intelligent, role-aware internal chatbot for FinSolve Technologies.

### Features
- 🔐 **JWT Authentication** — Secure login with role-based access
- 🤖 **RAG Pipeline** — Retrieval-Augmented Generation via ChromaDB + Groq LLaMA
- 🏢 **RBAC** — Department-level data isolation per user role
- 💬 **Multi-turn Chat** — Conversation history per session

### Roles
| Role | Accessible Departments |
|------|----------------------|
| C-Level | All departments |
| Finance | Finance + General |
| HR | HR + General |
| Marketing | Marketing + General |
| Engineering | Engineering + General |
| Employee | General only |

### Quick Start
1. `POST /api/auth/login` with email + password
2. Copy the `access_token` from the response
3. Click **Authorize** above and paste: `Bearer <token>`
4. `POST /api/chat/query` with your message
    """,
    lifespan    = lifespan,
    debug       = settings.debug,
)


# ── CORS ──────────────────────────────────────────────────────────────────────
# Allow frontend (React/Next.js) on localhost:3000 to call the API

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",   # Vite dev server
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials = True,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)


# ── Routers ───────────────────────────────────────────────────────────────────

app.include_router(auth_router)
app.include_router(chat_router)


# ── Root & Health Endpoints ───────────────────────────────────────────────────

@app.get("/", tags=["Root"])
def root():
    """API root — confirms the service is running."""
    return {
        "app":     settings.app_name,
        "version": settings.app_version,
        "status":  "running",
        "docs":    "/docs",
    }


@app.get("/health", tags=["Root"])
def health():
    """
    Public health check — no auth required.
    Returns service status and component health.
    """
    collections = list_available_collections()

    return {
        "status": "ok",
        "components": {
            "chromadb": {
                "status":      "ok" if collections else "degraded",
                "collections": collections,
            },
            "groq": {
                "status":    "ok" if settings.is_groq_configured else "not_configured",
                "model":     settings.groq_model,
            },
        },
        "version": settings.app_version,
    }


# ── Global Exception Handler ──────────────────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Catch-all for unhandled exceptions — returns clean JSON error."""
    return JSONResponse(
        status_code=500,
        content={
            "error":   "Internal server error",
            "detail":  str(exc) if settings.debug else "Something went wrong.",
            "status":  "error",
        },
    )
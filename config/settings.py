"""
FinSolve Technologies — App Settings
=====================================
Loads all configuration from the .env file using pydantic-settings.
Import `settings` anywhere in the app to access config values.

Usage:
    from config.settings import settings

    print(settings.groq_api_key)
    print(settings.jwt_secret_key)
"""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


# ── Settings Model ────────────────────────────────────────────────────────────

class Settings(BaseSettings):

    # ── Groq LLM ──────────────────────────────────────────────────────────────
    groq_api_key:  str  = ""
    groq_model:    str  = "llama3-70b-8192"

    # ── ChromaDB ──────────────────────────────────────────────────────────────
    chroma_dir:    str  = "embeddings"

    # ── FastAPI ───────────────────────────────────────────────────────────────
    app_host:      str  = "0.0.0.0"
    app_port:      int  = 8000
    debug:         bool = True

    # ── JWT Auth ──────────────────────────────────────────────────────────────
    jwt_secret_key:     str = "change_this_secret_in_production"
    jwt_algorithm:      str = "HS256"
    jwt_expire_minutes: int = 60

    # ── App Meta ──────────────────────────────────────────────────────────────
    app_name:    str = "FinSolve RAG Chatbot"
    app_version: str = "1.0.0"

    # ── Pydantic config — reads from .env file ─────────────────────────────
    model_config = SettingsConfigDict(
        env_file=Path(__file__).parent.parent / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Derived helpers ────────────────────────────────────────────────────────
    @property
    def chroma_path(self) -> Path:
        """Absolute path to the ChromaDB embeddings directory."""
        return Path(__file__).parent.parent / self.chroma_dir

    @property
    def is_groq_configured(self) -> bool:
        """True if a real Groq API key has been provided."""
        return bool(self.groq_api_key and self.groq_api_key != "gsk_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")


# ── Singleton ─────────────────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance (loaded once at startup)."""
    return Settings()


# Module-level shortcut — use this everywhere
settings = get_settings()
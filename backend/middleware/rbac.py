"""
FinSolve Technologies — RBAC Middleware
========================================
Handles JWT token creation, verification, and FastAPI dependency
injection for protecting routes based on user roles.

Usage in routes:
    from backend.middleware.rbac import get_current_user, require_roles

    @router.get("/finance-data")
    def get_finance(user = Depends(get_current_user)):
        ...

    @router.get("/admin-only")
    def admin(user = Depends(require_roles(["c_level"]))):
        ...
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from config.settings import settings
from config.roles    import get_user_by_id, get_allowed_depts, ROLE_PERMISSIONS

# ── OAuth2 scheme — expects Bearer token in Authorization header ───────────────
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


# ── Token Schema ──────────────────────────────────────────────────────────────

def create_access_token(user: dict) -> str:
    """
    Create a signed JWT for the given user dict.

    Payload includes:
        sub   → user_id
        name  → display name
        role  → role key
        depts → list of accessible departments
        exp   → expiry timestamp
    """
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.jwt_expire_minutes
    )

    payload = {
        "sub":   user["user_id"],
        "name":  user["name"],
        "role":  user["role"],
        "depts": get_allowed_depts(user["role"]),
        "exp":   expire,
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> dict:
    """
    Decode and validate a JWT token.

    Raises:
        HTTPException 401 — if token is invalid or expired.
    """
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        return payload

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ── FastAPI Dependencies ──────────────────────────────────────────────────────

def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> dict:
    """
    FastAPI dependency — extracts and returns the current authenticated user.

    Injects into route handlers via:
        user = Depends(get_current_user)

    Returns dict with keys: user_id, name, role, depts
    """
    payload = decode_access_token(token)

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token payload is missing user ID.",
        )

    # Verify user still exists
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found. Account may have been removed.",
        )

    return {
        "user_id": user_id,
        "name":    payload.get("name", user["name"]),
        "role":    payload.get("role", user["role"]),
        "depts":   payload.get("depts", get_allowed_depts(user["role"])),
    }


def require_roles(allowed_roles: list[str]):
    """
    FastAPI dependency factory — restricts a route to specific roles only.

    Usage:
        @router.get("/c-level-only")
        def secret(user = Depends(require_roles(["c_level"]))):
            ...
    """
    def _checker(current_user: dict = Depends(get_current_user)) -> dict:
        if current_user["role"] not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Access denied. This endpoint requires one of: "
                    f"{', '.join(allowed_roles)}. "
                    f"Your role: {current_user['role']}."
                ),
            )
        return current_user
    return _checker


def require_dept_access(dept: str):
    """
    FastAPI dependency factory — checks if user can access a specific department.

    Usage:
        @router.get("/finance/reports")
        def reports(user = Depends(require_dept_access("finance"))):
            ...
    """
    def _checker(current_user: dict = Depends(get_current_user)) -> dict:
        if dept not in current_user["depts"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"You do not have access to {dept.upper()} department data. "
                    f"Contact your manager if you need access."
                ),
            )
        return current_user
    return _checker


# ── Utility ───────────────────────────────────────────────────────────────────

def get_user_context(user: dict) -> dict:
    """
    Build a clean context dict to pass into the RAG pipeline.
    Keeps route handlers thin.
    """
    return {
        "user_id":   user["user_id"],
        "user_name": user["name"],
        "user_role": user["role"],
        "depts":     user["depts"],
    }
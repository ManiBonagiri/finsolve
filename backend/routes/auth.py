"""
FinSolve Technologies — Auth Routes
=====================================
Handles user login, token refresh, and profile endpoints.

Endpoints:
    POST /api/auth/login     → Login with email + password, get JWT
    GET  /api/auth/me        → Get current user profile
    POST /api/auth/logout    → Client-side logout (clears token)
    GET  /api/auth/roles     → List all roles (dev/debug only)
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr

from backend.middleware.rbac import (
    create_access_token,
    get_current_user,
    require_roles,
)
from config.roles    import get_user_by_email, ROLE_PERMISSIONS, all_role_keys
from config.settings import settings

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


# ── Request / Response Schemas ────────────────────────────────────────────────

class LoginRequest(BaseModel):
    email:    str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    user_id:      str
    name:         str
    role:         str
    role_label:   str
    depts:        list[str]
    expires_in:   int          # seconds


class UserProfileResponse(BaseModel):
    user_id:     str
    name:        str
    role:        str
    role_label:  str
    depts:       list[str]
    can_query_all: bool


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest):
    """
    Authenticate with email + password.
    Returns a JWT access token on success.
    """
    # Look up user
    user = get_user_by_email(body.email)

    # Validate credentials
    if not user or user["password"] != body.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Generate JWT
    token = create_access_token(user)

    role_info = ROLE_PERMISSIONS.get(user["role"], {})

    return LoginResponse(
        access_token = token,
        user_id      = user["user_id"],
        name         = user["name"],
        role         = user["role"],
        role_label   = role_info.get("label", user["role"]),
        depts        = role_info.get("depts", []),
        expires_in   = settings.jwt_expire_minutes * 60,
    )


@router.get("/me", response_model=UserProfileResponse)
def get_profile(current_user: dict = Depends(get_current_user)):
    """
    Returns the profile of the currently logged-in user.
    Requires a valid Bearer token.
    """
    role      = current_user["role"]
    role_info = ROLE_PERMISSIONS.get(role, {})

    return UserProfileResponse(
        user_id       = current_user["user_id"],
        name          = current_user["name"],
        role          = role,
        role_label    = role_info.get("label", role),
        depts         = current_user["depts"],
        can_query_all = role_info.get("can_query_all", False),
    )


@router.post("/logout")
def logout(current_user: dict = Depends(get_current_user)):
    """
    Logout endpoint — JWT is stateless so actual invalidation
    happens client-side (delete token from storage).
    """
    return {
        "message": f"Goodbye, {current_user['name']}! You have been logged out.",
        "status":  "success",
    }


@router.get("/roles")
def list_roles(current_user: dict = Depends(require_roles(["c_level"]))):
    """
    Returns all role definitions.
    Restricted to C-Level users only.
    """
    return {
        "roles": [
            {
                "key":          key,
                "label":        info["label"],
                "depts":        info["depts"],
                "description":  info["description"],
                "can_query_all": info["can_query_all"],
            }
            for key, info in ROLE_PERMISSIONS.items()
        ]
    }
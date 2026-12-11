"""Authentication and authorization dependencies.

* Identity comes only from a verified Supabase JWT (signature, expiry, audience).
* Roles come only from the `user_roles` table — never from the token, request body or signup fields.
* Ownership checks are centralised in `get_owned` so every resource route uses the same rule.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, TypeVar

import jwt
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.models import User, UserRole

T = TypeVar("T")


@dataclass(frozen=True)
class CurrentUser:
    id: uuid.UUID
    email: str
    user: User


@lru_cache
def _jwks_client(url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(url, cache_keys=True, lifespan=3600)


def decode_token(token: str) -> dict[str, Any]:
    s = get_settings()
    options = {"require": ["exp", "sub", "aud"]}
    try:
        if s.supabase_jwks_url:
            key = _jwks_client(s.supabase_jwks_url).get_signing_key_from_jwt(token).key
            return jwt.decode(token, key, algorithms=["RS256", "ES256"], audience=s.supabase_jwt_audience, options=options)
        secret = s.supabase_jwt_secret.get_secret_value()
        if not secret:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Authentication is not configured")
        return jwt.decode(token, secret, algorithms=["HS256"], audience=s.supabase_jwt_audience, options=options)
    except jwt.PyJWTError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired session") from exc


def _bearer(request: Request) -> str:
    header = request.headers.get("authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    return token


def get_current_user(request: Request, db: Session = Depends(get_db)) -> CurrentUser:
    claims = decode_token(_bearer(request))
    try:
        uid = uuid.UUID(str(claims["sub"]))
    except ValueError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid session subject") from exc
    email = str(claims.get("email") or "").strip().lower()
    user = db.get(User, uid)
    if user is None:
        if not email:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session has no email")
        user = User(id=uid, email=email)
        db.add(user)
        db.commit()
    if user.account_status != "active":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account is not active")
    request.state.user_id = str(uid)
    return CurrentUser(id=uid, email=user.email, user=user)


def require_processing_allowed(current: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    """Gate for any route that processes personal data beyond account basics
    (assessment answers, uploads, generation). Requires the age-assurance / consent step."""
    if not current.user.processing_allowed:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            detail={"code": "consent_required", "message": "Please complete the consent step first."},
        )
    return current


def has_role(db: Session, user_id: uuid.UUID, role: str) -> bool:
    return db.scalar(select(UserRole.id).where(UserRole.user_id == user_id, UserRole.role == role)) is not None


def require_admin(current: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)) -> CurrentUser:
    if not has_role(db, current.id, "admin"):
        # 404 rather than 403 so admin routes are not discoverable.
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")
    return current


def get_owned(db: Session, model: type[T], resource_id: uuid.UUID, user_id: uuid.UUID) -> T:
    """Fetch a user-owned row or raise 404. Same response for 'missing' and 'not yours' to avoid
    leaking existence of other students' resources (IDOR defence)."""
    obj = db.get(model, resource_id)
    if obj is None or getattr(obj, "user_id", None) != user_id or getattr(obj, "deleted_at", None) is not None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")
    return obj

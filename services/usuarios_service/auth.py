"""Codificación y decodificación de tokens JWT para usuarios_service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from django.conf import settings


class TokenError(Exception):
    """Excepción cuando un JWT es inválido o expiró."""


def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


def _build_claims(user_id: int, username: str, scope: str, expires_in: timedelta) -> dict[str, Any]:
    issued = _now()
    return {
        "user_id": user_id,
        "username": username,
        "scope": scope,
        "iat": int(issued.timestamp()),
        "exp": int((issued + expires_in).timestamp()),
    }


def issue_access_token(user_id: int, username: str) -> str:
    claims = _build_claims(
        user_id,
        username,
        scope="access",
        expires_in=timedelta(minutes=settings.JWT_ACCESS_TTL_MINUTES),
    )
    return jwt.encode(claims, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def issue_refresh_token(user_id: int, username: str) -> str:
    claims = _build_claims(
        user_id,
        username,
        scope="refresh",
        expires_in=timedelta(days=settings.JWT_REFRESH_TTL_DAYS),
    )
    return jwt.encode(claims, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except jwt.PyJWTError as exc:
        raise TokenError(str(exc)) from exc


def issue_token_pair(user) -> dict[str, str]:
    return {
        "access_token": issue_access_token(user.id, user.username),
        "refresh_token": issue_refresh_token(user.id, user.username),
        "token_type": "Bearer",
        "expires_in": settings.JWT_ACCESS_TTL_MINUTES * 60,
    }

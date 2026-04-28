"""Contrato uniforme de respuestas y errores entre servicios."""

from __future__ import annotations

from typing import Any

from django.utils.translation import gettext as _
from shared.domain.exceptions import ConflictError, DomainError, NotFoundError, ValidationError


def success(payload: Any, status: int = 200) -> tuple[Any, int]:
    return payload, status


def error_payload(code: str, message: str) -> dict[str, str]:
    return {"code": code, "message": message}


def first_error_message(errors: Any) -> str:
    if isinstance(errors, dict):
        for value in errors.values():
            return first_error_message(value)
    if isinstance(errors, list) and errors:
        return first_error_message(errors[0])
    return str(errors)


def serializer_error(errors: Any, status: int = 400) -> tuple[dict[str, str], int]:
    message = first_error_message(errors) or _("Datos inválidos para la operación")
    return error_payload("validation_error", message), status


def domain_error(exc: DomainError) -> tuple[dict[str, str], int]:
    if isinstance(exc, NotFoundError):
        return error_payload("not_found", str(exc)), 404
    if isinstance(exc, ConflictError):
        return error_payload("conflict", str(exc)), 409
    if isinstance(exc, ValidationError):
        return error_payload("validation_error", str(exc)), 400
    return error_payload("domain_error", str(exc) or _("Error de dominio")), 400

"""Handlers de usuarios compartidos entre Flask y Django."""

from __future__ import annotations

from django.contrib.auth import get_user_model
from django.utils.translation import gettext as _

from services.common.contracts import error_payload, success


def _serialize_account(user) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "estado_cuenta": getattr(user, "estado_cuenta", "ACTIVA"),
        "strikes_no_show": getattr(user, "strikes_no_show", 0),
    }


def handle_cuenta(query_params: dict | None = None):
    query_params = query_params or {}
    user_id = query_params.get("usuario_id") or query_params.get("user_id")
    user_model = get_user_model()
    if user_id:
        user = user_model.objects.filter(pk=user_id).first()
    else:
        user = (
            user_model.objects.filter(username="demo_cargaya").first()
            or user_model.objects.order_by("id").first()
        )
    if not user:
        return error_payload("not_found", _("Usuario no encontrado")), 404
    return success(_serialize_account(user))

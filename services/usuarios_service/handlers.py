"""Handlers compartidos del usuarios_service.

Cada función retorna `(payload, http_status)` para que tanto la app Flask como el
BFF Django (cuando SERVICE_PROXY_ENABLED=0) puedan reutilizarlos in-process.
"""

from __future__ import annotations

from typing import Any

from django.contrib.auth import authenticate
from django.utils.translation import gettext as _

from services.common.contracts import error_payload, serializer_error, success
from services.usuarios_service.auth import TokenError, decode_token, issue_token_pair
from services.usuarios_service.serializers import (
    LoginSerializer,
    MetodoPagoSerializer,
    RegistroSerializer,
    UsuarioSerializer,
    VehiculoSerializer,
)
from shared.domain.enums import EstadoCuenta
from usuarios.models import MetodoPago, Usuario, Vehiculo


# ---------- helpers ----------

def _extract_bearer(authorization: str | None) -> str | None:
    if not authorization:
        return None
    if authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1].strip()
    return None


def _authenticate_user(authorization: str | None) -> tuple[Usuario | None, tuple[dict, int] | None]:
    token = _extract_bearer(authorization)
    if not token:
        return None, (error_payload("unauthorized", _("Autenticación requerida.")), 401)
    try:
        claims = decode_token(token)
    except TokenError:
        return None, (error_payload("invalid_token", _("Token inválido o expirado.")), 401)
    user = Usuario.objects.filter(pk=claims.get("user_id")).first()
    if not user:
        return None, (error_payload("not_found", _("Usuario no encontrado")), 404)
    return user, None


def _request_authorization(request_like: Any) -> str | None:
    """Acepta tanto request DRF (.headers) como objetos con .get."""
    headers = getattr(request_like, "headers", None)
    if headers is None:
        return None
    if hasattr(headers, "get"):
        return headers.get("Authorization") or headers.get("authorization")
    return None


# ---------- auth ----------

def handle_registro(payload: dict):
    serializer = RegistroSerializer(data=payload)
    if not serializer.is_valid():
        return serializer_error(serializer.errors)
    user = serializer.save()
    tokens = issue_token_pair(user)
    return success({"user": UsuarioSerializer(user).data, **tokens}, 201)


def handle_login(payload: dict):
    serializer = LoginSerializer(data=payload)
    if not serializer.is_valid():
        return serializer_error(serializer.errors)
    user = authenticate(
        username=serializer.validated_data["username"],
        password=serializer.validated_data["password"],
    )
    if user is None:
        return error_payload("invalid_credentials", _("Credenciales inválidas.")), 401
    tokens = issue_token_pair(user)
    return success({"user": UsuarioSerializer(user).data, **tokens})


def handle_refresh(payload: dict):
    refresh = (payload or {}).get("refresh_token")
    if not refresh:
        return error_payload("invalid_token", _("Token inválido o expirado.")), 401
    try:
        claims = decode_token(refresh)
    except TokenError:
        return error_payload("invalid_token", _("Token inválido o expirado.")), 401
    if claims.get("scope") != "refresh":
        return error_payload("invalid_token", _("Token inválido o expirado.")), 401
    user = Usuario.objects.filter(pk=claims.get("user_id")).first()
    if not user:
        return error_payload("not_found", _("Usuario no encontrado")), 404
    return success(issue_token_pair(user))


# ---------- perfil ----------

def handle_me(request_like: Any):
    user, err = _authenticate_user(_request_authorization(request_like))
    if err:
        return err
    return success(UsuarioSerializer(user).data)


def handle_me_update(request_like: Any, payload: dict):
    user, err = _authenticate_user(_request_authorization(request_like))
    if err:
        return err
    serializer = UsuarioSerializer(user, data=payload or {}, partial=True)
    if not serializer.is_valid():
        return serializer_error(serializer.errors)
    serializer.save()
    return success(serializer.data)


# ---------- vehiculos ----------

def handle_vehiculos_list(request_like: Any):
    user, err = _authenticate_user(_request_authorization(request_like))
    if err:
        return err
    qs = Vehiculo.objects.filter(usuario=user).order_by("id")
    return success(VehiculoSerializer(qs, many=True).data)


def handle_vehiculo_create(request_like: Any, payload: dict):
    user, err = _authenticate_user(_request_authorization(request_like))
    if err:
        return err
    serializer = VehiculoSerializer(data=payload or {})
    if not serializer.is_valid():
        return serializer_error(serializer.errors)
    vehiculo = serializer.save(usuario=user)
    return success(VehiculoSerializer(vehiculo).data, 201)


def handle_vehiculo_delete(request_like: Any, vehiculo_id: int):
    user, err = _authenticate_user(_request_authorization(request_like))
    if err:
        return err
    vehiculo = Vehiculo.objects.filter(pk=vehiculo_id, usuario=user).first()
    if not vehiculo:
        return error_payload("not_found", _("Vehiculo no encontrado")), 404
    vehiculo.delete()
    return success({"deleted": True})


# ---------- metodos de pago ----------

def handle_metodos_pago_list(request_like: Any):
    user, err = _authenticate_user(_request_authorization(request_like))
    if err:
        return err
    qs = MetodoPago.objects.filter(usuario=user)
    return success(MetodoPagoSerializer(qs, many=True).data)


def handle_metodo_pago_create(request_like: Any, payload: dict):
    user, err = _authenticate_user(_request_authorization(request_like))
    if err:
        return err
    serializer = MetodoPagoSerializer(data=payload or {})
    if not serializer.is_valid():
        return serializer_error(serializer.errors)
    metodo = serializer.save(usuario=user)
    if metodo.es_principal:
        MetodoPago.objects.filter(usuario=user).exclude(pk=metodo.pk).update(es_principal=False)
    return success(MetodoPagoSerializer(metodo).data, 201)


def handle_metodo_pago_delete(request_like: Any, metodo_id: int):
    user, err = _authenticate_user(_request_authorization(request_like))
    if err:
        return err
    metodo = MetodoPago.objects.filter(pk=metodo_id, usuario=user).first()
    if not metodo:
        return error_payload("not_found", _("Método de pago no encontrado.")), 404
    metodo.delete()
    return success({"deleted": True})


# ---------- internos (consumidos por otros microservicios) ----------

def handle_internal_increment_strike(usuario_id: int, umbral_bloqueo: int) -> tuple[dict, int]:
    user = Usuario.objects.filter(pk=usuario_id).first()
    if not user:
        return error_payload("not_found", _("Usuario no encontrado")), 404
    user.strikes_no_show += 1
    update_fields = ["strikes_no_show"]
    if user.strikes_no_show >= umbral_bloqueo:
        user.estado_cuenta = EstadoCuenta.BLOQUEADA
        update_fields.append("estado_cuenta")
    user.save(update_fields=update_fields)
    return success({
        "id": user.id,
        "strikes_no_show": user.strikes_no_show,
        "estado_cuenta": user.estado_cuenta,
    })


def handle_internal_user_detail(usuario_id: int) -> tuple[dict, int]:
    user = Usuario.objects.filter(pk=usuario_id).first()
    if not user:
        return error_payload("not_found", _("Usuario no encontrado")), 404
    return success(UsuarioSerializer(user).data)

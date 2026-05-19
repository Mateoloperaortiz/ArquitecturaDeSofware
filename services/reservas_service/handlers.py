"""Handlers de reservas compartidos entre Flask y Django."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.utils import timezone

from api.dependencies import get_cobro_service, get_reserva_service
from api.serializers import CheckInSerializer, DisponibilidadQuerySerializer, ReservaCreateSerializer, ReservaSerializer
from reservas.models import Reserva
from services.common.contracts import domain_error, serializer_error, success
from services.common.events import publish_event
from services.common.http_client import ServiceHttpError, request_json
from shared.domain.enums import EstadoReserva, TipoCobro, TipoReferencia
from shared.domain.exceptions import ConflictError, DomainError


def _serialize_disponibilidad(cargadores):
    return [
        {
            "id": c.id,
            "estacion_id": c.estacion_id,
            "estacion_nombre": c.estacion.nombre,
            "potencia_kw": str(c.potencia_kw),
            "tipos_conector": c.tipos_conector,
            "estado": c.estado,
        }
        for c in cargadores
    ]


def _create_charge_payload(referencia_tipo: str, referencia_id: int, tipo: str, monto: Decimal) -> dict:
    return {
        "referencia_tipo": referencia_tipo,
        "referencia_id": referencia_id,
        "tipo": tipo,
        "monto": str(monto),
        "capturar": True,
    }


def _charge_no_show(reserva_id: int, monto: Decimal):
    payload = _create_charge_payload(TipoReferencia.RESERVA, reserva_id, TipoCobro.NO_SHOW, monto)
    try:
        response_payload, _ = request_json(
            "POST",
            f"{settings.PAGOS_SERVICE_URL}/internal/cobros",
            json_body=payload,
            retries=0,
        )
        return response_payload
    except (ServiceHttpError, OSError):
        return ReservaChargeFallback().create(payload)


def _register_no_show_strike(usuario_id: int) -> dict | None:
    """Notifica al usuarios_service para que incremente strikes y bloquee si corresponde.

    Si SERVICE_PROXY_ENABLED=False (tests/dev) ejecuta el handler in-process.
    Si la llamada HTTP falla, hace fallback in-process para no perder el evento.
    """
    if not settings.SERVICE_PROXY_ENABLED:
        from services.usuarios_service.handlers import handle_internal_increment_strike

        payload, _status = handle_internal_increment_strike(usuario_id, settings.UMBRAL_BLOQUEO_NO_SHOW)
        return payload

    url = f"{settings.USUARIOS_SERVICE_URL}/internal/usuarios/{usuario_id}/strikes"
    try:
        response_payload, _status = request_json("POST", url, json_body={}, retries=0)
        return response_payload
    except (ServiceHttpError, OSError):
        from services.usuarios_service.handlers import handle_internal_increment_strike

        payload, _status = handle_internal_increment_strike(usuario_id, settings.UMBRAL_BLOQUEO_NO_SHOW)
        return payload


class ReservaChargeFallback:
    def create(self, payload: dict):
        return ReservaSerializerMixin.serialize_charge(
            get_cobro_service().generar_cobro(
                referencia_tipo=payload["referencia_tipo"],
                referencia_id=payload["referencia_id"],
                tipo=payload["tipo"],
                monto=Decimal(payload["monto"]),
                capturar=payload.get("capturar", False),
            )
        )


class ReservaSerializerMixin:
    @staticmethod
    def serialize_charge(cobro):
        return {
            "id": cobro.id,
            "referencia_tipo": cobro.referencia_tipo,
            "referencia_id": cobro.referencia_id,
            "tipo": cobro.tipo,
            "monto": str(cobro.monto),
            "estado": cobro.estado,
            "transaccion_id": cobro.transaccion_id,
        }


def handle_disponibilidad(query_params: dict):
    serializer = DisponibilidadQuerySerializer(data=query_params)
    if not serializer.is_valid():
        return serializer_error(serializer.errors)
    try:
        cargadores = get_reserva_service().disponibilidad(**serializer.validated_data)
    except DomainError as exc:
        return domain_error(exc)
    return success(_serialize_disponibilidad(cargadores))


def handle_reserva_create(payload: dict):
    serializer = ReservaCreateSerializer(data=payload)
    if not serializer.is_valid():
        return serializer_error(serializer.errors)
    try:
        reserva = get_reserva_service().crear_reserva(**serializer.validated_data)
    except DomainError as exc:
        return domain_error(exc)
    return success(ReservaSerializer(reserva).data, 201)


def handle_reserva_confirmar(reserva_id: int):
    try:
        reserva = get_reserva_service().confirmar_reserva(reserva_id)
    except DomainError as exc:
        return domain_error(exc)
    publish_event("reserva.confirmada", {"reserva_id": reserva.id, "estado": reserva.estado})
    return success(ReservaSerializer(reserva).data)


def handle_reserva_check_in(reserva_id: int, payload: dict):
    serializer = CheckInSerializer(data=payload)
    if not serializer.is_valid():
        return serializer_error(serializer.errors)
    try:
        reserva = get_reserva_service().registrar_check_in(reserva_id, serializer.validated_data["token_check_in"])
    except DomainError as exc:
        return domain_error(exc)
    return success(ReservaSerializer(reserva).data)


def handle_reserva_cancelar(reserva_id: int):
    try:
        reserva = get_reserva_service().cancelar_reserva(reserva_id)
    except DomainError as exc:
        return domain_error(exc)
    publish_event("reserva.cancelada", {"reserva_id": reserva.id, "estado": reserva.estado})
    return success(ReservaSerializer(reserva).data)


def process_no_show_overdue() -> tuple[dict, int]:
    procesadas = 0
    referencia = timezone.now()
    confirmadas = Reserva.objects.select_related("usuario").filter(estado=EstadoReserva.CONFIRMADA)

    for reserva in confirmadas:
        limite = reserva.ventana_inicio + timedelta(minutes=reserva.gracia_minutos)
        if referencia <= limite:
            continue
        if reserva.estado == EstadoReserva.NO_SHOW:
            continue
        reserva.estado = EstadoReserva.NO_SHOW
        reserva.save(update_fields=["estado"])
        _register_no_show_strike(reserva.usuario_id)
        _charge_no_show(reserva.id, Decimal(settings.PENALIDAD_NO_SHOW))
        publish_event("reserva.no_show", {"reserva_id": reserva.id, "usuario_id": reserva.usuario_id})
        procesadas += 1

    return success({"processed": procesadas})

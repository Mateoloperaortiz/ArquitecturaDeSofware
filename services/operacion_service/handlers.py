"""Handlers de operación compartidos entre Flask y Django."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import Case, IntegerField, Value, When
from django.utils import timezone
from django.utils.translation import gettext as _

from api.dependencies import get_cobro_service, get_sesion_service
from api.serializers import FinalizarSesionSerializer, IniciarSesionSerializer
from operacion.models import Estacion, SesionCarga
from services.common.contracts import domain_error, serializer_error, success
from services.common.events import publish_event
from services.common.http_client import ServiceHttpError, request_json
from shared.domain.enums import EstadoCargador, EstadoReserva, EstadoSesion, TipoCobro, TipoReferencia
from shared.domain.exceptions import ConflictError, DomainError, NotFoundError, ValidationError
from shared.utils.money import decimalize


def list_estaciones_payload():
    estaciones = (
        Estacion.objects.prefetch_related("cargadores")
        .annotate(
            prioridad_origen=Case(
                When(origen=Estacion.ORIGEN_OPEN_CHARGE_MAP, then=Value(0)),
                default=Value(1),
                output_field=IntegerField(),
            )
        )
        .order_by("prioridad_origen", "nombre")
    )
    return [
        {
            "id": estacion.id,
            "nombre": estacion.nombre,
            "ubicacion": estacion.ubicacion,
            "horario": estacion.horario,
            "operador": estacion.operador,
            "activa": estacion.activa,
            "origen": estacion.origen,
            "latitud": float(estacion.latitud) if estacion.latitud is not None else None,
            "longitud": float(estacion.longitud) if estacion.longitud is not None else None,
            "cargadores": [
                {
                    "id": cargador.id,
                    "potencia_kw": str(cargador.potencia_kw),
                    "tipos_conector": cargador.tipos_conector,
                    "estado": cargador.estado,
                }
                for cargador in estacion.cargadores.all()
            ],
        }
        for estacion in estaciones
    ]


def _serialize_charge(cobro):
    return {
        "id": cobro.id,
        "referencia_tipo": cobro.referencia_tipo,
        "referencia_id": cobro.referencia_id,
        "tipo": cobro.tipo,
        "monto": str(cobro.monto),
        "estado": cobro.estado,
        "transaccion_id": cobro.transaccion_id,
    }


def _create_charge(referencia_tipo: str, referencia_id: int, tipo: str, monto: Decimal):
    payload = {
        "referencia_tipo": referencia_tipo,
        "referencia_id": referencia_id,
        "tipo": tipo,
        "monto": str(monto),
        "capturar": True,
    }
    try:
        charge_payload, _ = request_json(
            "POST",
            f"{settings.PAGOS_SERVICE_URL}/internal/cobros",
            json_body=payload,
        )
        return charge_payload
    except (ServiceHttpError, OSError):
        return _serialize_charge(
            get_cobro_service().generar_cobro(
                referencia_tipo=referencia_tipo,
                referencia_id=referencia_id,
                tipo=tipo,
                monto=monto,
                capturar=True,
            )
        )


def _get_sesion(sesion_id: int) -> SesionCarga:
    try:
        return SesionCarga.objects.select_related("reserva", "reserva__cargador").get(pk=sesion_id)
    except SesionCarga.DoesNotExist as exc:
        raise NotFoundError(_("Sesion no encontrada")) from exc


def _calcular_costo_energia(kwh_consumidos: Decimal) -> Decimal:
    tarifa = decimalize(settings.TARIFA_KWH)
    return decimalize(decimalize(kwh_consumidos) * tarifa)


def _calcular_idle_fee(sesion: SesionCarga) -> Decimal:
    if not sesion.fin_carga_real or not sesion.liberado_en:
        return Decimal("0")
    tolerancia = timedelta(minutes=settings.IDLE_TOLERANCIA_MINUTOS)
    exceso = sesion.liberado_en - sesion.fin_carga_real - tolerancia
    if exceso.total_seconds() <= 0:
        return Decimal("0")
    minutos = Decimal(str(exceso.total_seconds() / 60))
    tarifa_idle = decimalize(settings.TARIFA_IDLE_POR_MINUTO)
    return decimalize(minutos * tarifa_idle)


def handle_estaciones_list():
    return success(list_estaciones_payload())


def handle_sesion_iniciar(payload: dict):
    serializer = IniciarSesionSerializer(data=payload)
    if not serializer.is_valid():
        return serializer_error(serializer.errors)
    try:
        sesion = get_sesion_service().iniciar_sesion(serializer.validated_data["reserva_id"])
    except DomainError as exc:
        return domain_error(exc)
    publish_event("sesion.iniciada", {"sesion_id": sesion.id, "reserva_id": sesion.reserva_id})
    return success({"id": sesion.id, "reserva_id": sesion.reserva_id, "estado": sesion.estado}, 201)


def handle_sesion_finalizar(sesion_id: int, payload: dict):
    serializer = FinalizarSesionSerializer(data=payload)
    if not serializer.is_valid():
        return serializer_error(serializer.errors)
    try:
        sesion, cobros = _finalizar_sesion_distribuida(sesion_id, **serializer.validated_data)
    except DomainError as exc:
        return domain_error(exc)
    publish_event(
        "sesion.finalizada",
        {"sesion_id": sesion.id, "reserva_id": sesion.reserva_id, "cobros": cobros},
    )
    return success({"sesion_id": sesion.id, "estado": sesion.estado, "cobros": cobros})


@transaction.atomic
def _finalizar_sesion_distribuida(
    sesion_id: int,
    kwh_consumidos: Decimal,
    liberado_en=None,
) -> tuple[SesionCarga, list]:
    sesion = _get_sesion(sesion_id)
    if sesion.estado != EstadoSesion.INICIADA:
        raise ConflictError(_("Solo una sesion iniciada puede finalizarse"))
    fin = timezone.now()
    if liberado_en is not None and liberado_en < fin:
        raise ValidationError(_("La fecha de liberacion no puede ser anterior al fin de carga"))

    sesion.fin_carga_real = fin
    sesion.liberado_en = liberado_en or fin
    sesion.kwh_consumidos = decimalize(kwh_consumidos)
    sesion.estado = EstadoSesion.FINALIZADA
    sesion.save(update_fields=["fin_carga_real", "liberado_en", "kwh_consumidos", "estado"])

    if sesion.reserva.estado != EstadoReserva.CHECKED_IN:
        raise ConflictError(_("Solo reservas checked-in pueden completarse"))
    sesion.reserva.estado = EstadoReserva.COMPLETADA
    sesion.reserva.save(update_fields=["estado"])

    sesion.reserva.cargador.estado = EstadoCargador.DISPONIBLE
    sesion.reserva.cargador.save(update_fields=["estado"])

    cobros = [
        _create_charge(
            TipoReferencia.SESION,
            sesion.id,
            TipoCobro.ENERGIA,
            _calcular_costo_energia(sesion.kwh_consumidos),
        )
    ]

    idle_fee = _calcular_idle_fee(sesion)
    if idle_fee > Decimal("0"):
        cobros.append(_create_charge(TipoReferencia.SESION, sesion.id, TipoCobro.IDLE, idle_fee))

    return sesion, cobros

"""Servicios de aplicacion para sesiones de carga."""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Optional

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from operacion.models import SesionCarga
from pagos.application.cobro_service import CobroService
from reservas.models import Reserva
from shared.domain.enums import EstadoCargador, EstadoReserva, EstadoSesion, TipoCobro, TipoReferencia
from shared.domain.exceptions import ConflictError, NotFoundError, ValidationError
from shared.utils.money import decimalize


class SesionCargaService:
    def __init__(self, cobro_service: CobroService):
        self._cobro_service = cobro_service

    @transaction.atomic
    def iniciar_sesion(self, reserva_id: int) -> SesionCarga:
        reserva = self._get_reserva(reserva_id)
        if reserva.estado != EstadoReserva.CHECKED_IN:
            raise ConflictError(_("La reserva debe estar en checked-in para iniciar sesion"))
        if hasattr(reserva, "sesion_carga"):
            raise ConflictError(_("La reserva ya tiene una sesion asociada"))
        reserva.cargador.estado = EstadoCargador.OCUPADO
        reserva.cargador.save(update_fields=["estado"])
        return SesionCarga.objects.create(reserva=reserva, inicio_real=timezone.now())

    @transaction.atomic
    def finalizar_sesion(
        self,
        sesion_id: int,
        kwh_consumidos: Decimal,
        liberado_en: Optional[datetime] = None,
    ) -> tuple[SesionCarga, list]:
        sesion = self._get_sesion(sesion_id)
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

        cobros = []
        cobro_energia = self._cobro_service.generar_cobro(
            referencia_tipo=TipoReferencia.SESION,
            referencia_id=sesion.id,
            tipo=TipoCobro.ENERGIA,
            monto=self._calcular_costo_energia(sesion.kwh_consumidos),
            capturar=True,
        )
        cobros.append(cobro_energia)

        idle_fee = self._calcular_idle_fee(sesion)
        if idle_fee > Decimal("0"):
            cobro_idle = self._cobro_service.generar_cobro(
                referencia_tipo=TipoReferencia.SESION,
                referencia_id=sesion.id,
                tipo=TipoCobro.IDLE,
                monto=idle_fee,
                capturar=True,
            )
            cobros.append(cobro_idle)
        return sesion, cobros

    def calcular_costo_total(self, sesion: SesionCarga) -> Decimal:
        return self._calcular_costo_energia(sesion.kwh_consumidos) + self._calcular_idle_fee(sesion)

    def _calcular_costo_energia(self, kwh_consumidos: Decimal) -> Decimal:
        tarifa = decimalize(settings.TARIFA_KWH)
        return decimalize(decimalize(kwh_consumidos) * tarifa)

    def _calcular_idle_fee(self, sesion: SesionCarga) -> Decimal:
        if not sesion.fin_carga_real or not sesion.liberado_en:
            return Decimal("0")
        tolerancia = timedelta(minutes=settings.IDLE_TOLERANCIA_MINUTOS)
        exceso = sesion.liberado_en - sesion.fin_carga_real - tolerancia
        if exceso.total_seconds() <= 0:
            return Decimal("0")
        minutos = Decimal(str(exceso.total_seconds() / 60))
        tarifa_idle = decimalize(settings.TARIFA_IDLE_POR_MINUTO)
        return decimalize(minutos * tarifa_idle)

    def _get_reserva(self, reserva_id: int) -> Reserva:
        try:
            return Reserva.objects.get(pk=reserva_id)
        except Reserva.DoesNotExist as exc:
            raise NotFoundError(_("Reserva no encontrada")) from exc

    def _get_sesion(self, sesion_id: int) -> SesionCarga:
        try:
            return SesionCarga.objects.select_related("reserva").get(pk=sesion_id)
        except SesionCarga.DoesNotExist as exc:
            raise NotFoundError(_("Sesion no encontrada")) from exc

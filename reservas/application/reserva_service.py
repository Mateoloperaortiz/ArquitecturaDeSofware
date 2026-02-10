"""Servicios de aplicacion para reservas."""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Optional

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from operacion.models import Cargador
from pagos.application.cobro_service import CobroService
from reservas.domain.reserva_builder import ReservaBuilder
from reservas.models import Reserva
from shared.domain.enums import EstadoReserva, TipoCobro, TipoReferencia
from shared.domain.exceptions import NotFoundError
from usuarios.models import Usuario, Vehiculo


class ReservaService:
    def __init__(self, cobro_service: CobroService):
        self._cobro_service = cobro_service

    def disponibilidad(
        self,
        inicio: datetime,
        fin: datetime,
        estacion_id: Optional[int] = None,
        tipo_conector: Optional[str] = None,
    ):
        queryset = Cargador.objects.select_related("estacion")
        if estacion_id:
            queryset = queryset.filter(estacion_id=estacion_id)
        disponibles = []
        for cargador in queryset:
            if tipo_conector and tipo_conector not in cargador.tipos_conector:
                continue
            if not cargador.estacion.esta_abierta(inicio):
                continue
            if cargador.verificar_disponibilidad(inicio, fin):
                disponibles.append(cargador)
        return disponibles

    @transaction.atomic
    def crear_reserva(
        self,
        usuario_id: int,
        vehiculo_id: int,
        cargador_id: int,
        ventana_inicio: datetime,
        ventana_fin: datetime,
        gracia_minutos: Optional[int] = None,
    ) -> Reserva:
        usuario = self._get_usuario(usuario_id)
        vehiculo = self._get_vehiculo(vehiculo_id)
        cargador = self._get_cargador(cargador_id)
        builder = (
            ReservaBuilder()
            .con_usuario(usuario)
            .con_vehiculo(vehiculo)
            .con_cargador(cargador)
            .con_ventana(ventana_inicio, ventana_fin)
        )
        if gracia_minutos is not None:
            builder = builder.con_gracia(gracia_minutos)
        reserva = builder.build()
        reserva.save()
        return reserva

    def confirmar_reserva(self, reserva_id: int) -> Reserva:
        reserva = self._get_reserva(reserva_id)
        reserva.confirmar()
        return reserva

    def cancelar_reserva(self, reserva_id: int) -> Reserva:
        reserva = self._get_reserva(reserva_id)
        reserva.cancelar()
        return reserva

    def registrar_check_in(self, reserva_id: int, token: str) -> Reserva:
        reserva = self._get_reserva(reserva_id)
        reserva.registrar_check_in(token)
        return reserva

    @transaction.atomic
    def marcar_no_show_vencidas(self, referencia: Optional[datetime] = None) -> int:
        referencia = referencia or timezone.now()
        confirmadas = Reserva.objects.select_related("usuario").filter(
            estado=EstadoReserva.CONFIRMADA
        )
        procesadas = 0
        for reserva in confirmadas:
            limite = reserva.ventana_inicio + timedelta(minutes=reserva.gracia_minutos)
            if referencia <= limite:
                continue
            reserva.marcar_no_show()
            reserva.usuario.registrar_no_show()
            self._cobro_service.generar_cobro(
                referencia_tipo=TipoReferencia.RESERVA,
                referencia_id=reserva.id,
                tipo=TipoCobro.NO_SHOW,
                monto=Decimal(settings.PENALIDAD_NO_SHOW),
                capturar=True,
            )
            procesadas += 1
        return procesadas

    def _get_usuario(self, usuario_id: int) -> Usuario:
        try:
            return Usuario.objects.get(pk=usuario_id)
        except Usuario.DoesNotExist as exc:
            raise NotFoundError("Usuario no encontrado") from exc

    def _get_vehiculo(self, vehiculo_id: int) -> Vehiculo:
        try:
            return Vehiculo.objects.get(pk=vehiculo_id)
        except Vehiculo.DoesNotExist as exc:
            raise NotFoundError("Vehiculo no encontrado") from exc

    def _get_cargador(self, cargador_id: int) -> Cargador:
        try:
            return Cargador.objects.select_related("estacion").get(pk=cargador_id)
        except Cargador.DoesNotExist as exc:
            raise NotFoundError("Cargador no encontrado") from exc

    def _get_reserva(self, reserva_id: int) -> Reserva:
        try:
            return Reserva.objects.get(pk=reserva_id)
        except Reserva.DoesNotExist as exc:
            raise NotFoundError("Reserva no encontrada") from exc

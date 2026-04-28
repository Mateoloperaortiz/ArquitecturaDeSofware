"""Servicios de aplicacion para reservas."""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Optional

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from operacion.domain.horario import estacion_esta_abierta
from operacion.models import Cargador
from pagos.application.cobro_service import CobroService
from reservas.domain.reserva_builder import ReservaBuilder
from reservas.models import Reserva
from shared.domain.enums import EstadoCargador, EstadoCuenta, EstadoReserva, TipoCobro, TipoReferencia
from shared.domain.exceptions import ConflictError, NotFoundError, ValidationError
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
        if inicio >= fin:
            raise ValidationError(_("El rango de disponibilidad es invalido"))
        queryset = Cargador.objects.select_related("estacion")
        if estacion_id:
            queryset = queryset.filter(estacion_id=estacion_id)
        disponibles = []
        for cargador in queryset:
            if tipo_conector and tipo_conector not in cargador.tipos_conector:
                continue
            if not estacion_esta_abierta(cargador.estacion.horario, cargador.estacion.activa, inicio):
                continue
            if not self._cargador_disponible(cargador, inicio, fin):
                continue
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
        if reserva.estado != EstadoReserva.PENDIENTE:
            raise ConflictError(_("Solo una reserva pendiente puede confirmarse"))
        reserva.estado = EstadoReserva.CONFIRMADA
        reserva.save(update_fields=["estado"])
        return reserva

    def cancelar_reserva(self, reserva_id: int) -> Reserva:
        reserva = self._get_reserva(reserva_id)
        if reserva.estado in {EstadoReserva.NO_SHOW, EstadoReserva.COMPLETADA}:
            raise ConflictError(_("No se puede cancelar una reserva cerrada"))
        reserva.estado = EstadoReserva.CANCELADA
        reserva.save(update_fields=["estado"])
        return reserva

    def registrar_check_in(self, reserva_id: int, token: str) -> Reserva:
        reserva = self._get_reserva(reserva_id)
        if reserva.estado != EstadoReserva.CONFIRMADA:
            raise ConflictError(_("Solo una reserva confirmada permite check-in"))
        if token != reserva.token_check_in:
            raise ValidationError(_("Token de check-in invalido"))
        reserva.estado = EstadoReserva.CHECKED_IN
        reserva.check_in_realizado_en = timezone.now()
        reserva.save(update_fields=["estado", "check_in_realizado_en"])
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
            reserva.estado = EstadoReserva.NO_SHOW
            reserva.save(update_fields=["estado"])
            reserva.usuario.strikes_no_show += 1
            if reserva.usuario.strikes_no_show >= settings.UMBRAL_BLOQUEO_NO_SHOW:
                reserva.usuario.estado_cuenta = EstadoCuenta.BLOQUEADA
            reserva.usuario.save(update_fields=["strikes_no_show", "estado_cuenta"])
            self._cobro_service.generar_cobro(
                referencia_tipo=TipoReferencia.RESERVA,
                referencia_id=reserva.id,
                tipo=TipoCobro.NO_SHOW,
                monto=Decimal(settings.PENALIDAD_NO_SHOW),
                capturar=True,
            )
            procesadas += 1
        return procesadas

    def _cargador_disponible(self, cargador: Cargador, inicio: datetime, fin: datetime) -> bool:
        if cargador.estado != EstadoCargador.DISPONIBLE:
            return False
        estados_ocupantes = [
            EstadoReserva.PENDIENTE,
            EstadoReserva.CONFIRMADA,
            EstadoReserva.CHECKED_IN,
        ]
        return not Reserva.objects.filter(
            cargador_id=cargador.pk,
            estado__in=estados_ocupantes,
            ventana_inicio__lt=fin,
            ventana_fin__gt=inicio,
        ).exists()

    def _get_usuario(self, usuario_id: int) -> Usuario:
        try:
            return Usuario.objects.get(pk=usuario_id)
        except Usuario.DoesNotExist as exc:
            raise NotFoundError(_("Usuario no encontrado")) from exc

    def _get_vehiculo(self, vehiculo_id: int) -> Vehiculo:
        try:
            return Vehiculo.objects.get(pk=vehiculo_id)
        except Vehiculo.DoesNotExist as exc:
            raise NotFoundError(_("Vehiculo no encontrado")) from exc

    def _get_cargador(self, cargador_id: int) -> Cargador:
        try:
            return Cargador.objects.select_related("estacion").get(pk=cargador_id)
        except Cargador.DoesNotExist as exc:
            raise NotFoundError(_("Cargador no encontrado")) from exc

    def _get_reserva(self, reserva_id: int) -> Reserva:
        try:
            return Reserva.objects.get(pk=reserva_id)
        except Reserva.DoesNotExist as exc:
            raise NotFoundError(_("Reserva no encontrada")) from exc

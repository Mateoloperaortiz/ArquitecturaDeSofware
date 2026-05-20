"""Builder para crear reservas validas."""

from datetime import datetime, timedelta
from typing import Optional

from django.conf import settings
from django.utils import timezone
from django.utils.translation import gettext as _

from operacion.domain.horario import estacion_esta_abierta
from reservas.models import Reserva
from shared.domain.enums import EstadoCuenta, EstadoReserva
from shared.domain.exceptions import ConflictError, ValidationError


class ReservaBuilder:
    def __init__(self):
        self._usuario = None
        self._vehiculo = None
        self._cargador = None
        self._inicio: Optional[datetime] = None
        self._fin: Optional[datetime] = None
        self._gracia_minutos = settings.RESERVA_GRACIA_MINUTOS

    def con_usuario(self, usuario):
        self._usuario = usuario
        return self

    def con_vehiculo(self, vehiculo):
        self._vehiculo = vehiculo
        return self

    def con_cargador(self, cargador):
        self._cargador = cargador
        return self

    def con_ventana(self, inicio: datetime, fin: datetime):
        self._inicio = inicio
        self._fin = fin
        return self

    def con_gracia(self, gracia_minutos: int):
        self._gracia_minutos = gracia_minutos
        return self

    def _validar_campos_requeridos(self) -> None:
        if not all([self._usuario, self._vehiculo, self._cargador, self._inicio, self._fin]):
            raise ValidationError(_("Faltan campos para construir la reserva"))

    def _validar_ventana(self) -> None:
        if self._inicio is None or self._fin is None:
            raise ValidationError(_("La ventana de reserva es obligatoria"))
        if self._inicio >= self._fin:
            raise ValidationError(_("La ventana de reserva es invalida"))
        if self._inicio < timezone.now() - timedelta(minutes=1):
            raise ValidationError(_("La reserva debe iniciar en el futuro"))

    def _validar_usuario_habilitado(self) -> None:
        if (
            self._usuario.estado_cuenta != EstadoCuenta.ACTIVA
            or self._usuario.strikes_no_show >= settings.UMBRAL_BLOQUEO_NO_SHOW
        ):
            raise ValidationError(_("El usuario no puede reservar por estado o no-show"))

    def _validar_vehiculo_usuario(self) -> None:
        if self._vehiculo.usuario_id != self._usuario.id:
            raise ValidationError(_("El vehiculo no pertenece al usuario"))

    def _validar_estacion_y_conector(self) -> None:
        if self._inicio is None:
            raise ValidationError(_("La ventana de inicio es obligatoria"))
        if not estacion_esta_abierta(self._cargador.estacion.horario, self._cargador.estacion.activa, self._inicio):
            raise ValidationError(_("La estacion no estara abierta en esa franja"))
        if self._vehiculo.tipo_conector not in self._cargador.tipos_conector:
            raise ValidationError(_("El vehiculo no es compatible con el cargador"))

    def _validar_solapamiento(self) -> None:
        if self._inicio is None or self._fin is None:
            raise ValidationError(_("La ventana de reserva es obligatoria"))
        estados_conflictivos = [
            EstadoReserva.PENDIENTE,
            EstadoReserva.CONFIRMADA,
            EstadoReserva.CHECKED_IN,
        ]
        solapa = Reserva.objects.filter(
            cargador_id=self._cargador.id,
            estado__in=estados_conflictivos,
            ventana_inicio__lt=self._fin,
            ventana_fin__gt=self._inicio,
        ).exists()
        if solapa:
            raise ConflictError(_("El cargador ya tiene una reserva en esa franja"))

    def build(self) -> Reserva:
        self._validar_campos_requeridos()
        self._validar_ventana()
        self._validar_usuario_habilitado()
        self._validar_vehiculo_usuario()
        self._validar_estacion_y_conector()
        self._validar_solapamiento()
        return Reserva(
            usuario=self._usuario,
            vehiculo=self._vehiculo,
            cargador=self._cargador,
            ventana_inicio=self._inicio,
            ventana_fin=self._fin,
            gracia_minutos=self._gracia_minutos,
        )

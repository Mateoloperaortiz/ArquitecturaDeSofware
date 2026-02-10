"""Modelo de reservas."""

import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from shared.domain.enums import EstadoReserva
from shared.domain.exceptions import ValidationError


def default_gracia_minutos() -> int:
    return settings.RESERVA_GRACIA_MINUTOS


def default_token_check_in() -> str:
    return uuid.uuid4().hex


class Reserva(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reservas",
    )
    vehiculo = models.ForeignKey(
        "usuarios.Vehiculo",
        on_delete=models.PROTECT,
        related_name="reservas",
    )
    cargador = models.ForeignKey(
        "operacion.Cargador",
        on_delete=models.PROTECT,
        related_name="reservas",
    )
    ventana_inicio = models.DateTimeField()
    ventana_fin = models.DateTimeField()
    gracia_minutos = models.PositiveIntegerField(default=default_gracia_minutos)
    estado = models.CharField(
        max_length=20,
        choices=EstadoReserva.choices,
        default=EstadoReserva.PENDIENTE,
    )
    token_check_in = models.CharField(max_length=64, default=default_token_check_in)
    check_in_realizado_en = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["cargador", "ventana_inicio", "ventana_fin"]),
            models.Index(fields=["estado"]),
        ]

    def confirmar(self) -> None:
        if self.estado != EstadoReserva.PENDIENTE:
            raise ValidationError("Solo una reserva pendiente puede confirmarse")
        self.estado = EstadoReserva.CONFIRMADA
        self.save(update_fields=["estado"])

    def cancelar(self) -> None:
        if self.estado in {EstadoReserva.NO_SHOW, EstadoReserva.COMPLETADA}:
            raise ValidationError("No se puede cancelar una reserva cerrada")
        self.estado = EstadoReserva.CANCELADA
        self.save(update_fields=["estado"])

    def registrar_check_in(self, token: str) -> None:
        if self.estado != EstadoReserva.CONFIRMADA:
            raise ValidationError("Solo una reserva confirmada permite check-in")
        if token != self.token_check_in:
            raise ValidationError("Token de check-in invalido")
        self.estado = EstadoReserva.CHECKED_IN
        self.check_in_realizado_en = timezone.now()
        self.save(update_fields=["estado", "check_in_realizado_en"])

    def marcar_no_show(self) -> None:
        if self.estado != EstadoReserva.CONFIRMADA:
            raise ValidationError("Solo reservas confirmadas pueden marcarse no-show")
        self.estado = EstadoReserva.NO_SHOW
        self.save(update_fields=["estado"])

    def completar(self) -> None:
        if self.estado != EstadoReserva.CHECKED_IN:
            raise ValidationError("Solo reservas checked-in pueden completarse")
        self.estado = EstadoReserva.COMPLETADA
        self.save(update_fields=["estado"])

    def __str__(self) -> str:
        return f"Reserva {self.pk} - {self.estado}"

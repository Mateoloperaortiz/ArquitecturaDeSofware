"""Modelo de reservas."""

import uuid

from django.conf import settings
from django.db import models

from shared.domain.enums import EstadoReserva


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

    def __str__(self) -> str:
        return f"Reserva {self.pk} - {self.estado}"

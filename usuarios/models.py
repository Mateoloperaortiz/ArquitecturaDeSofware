"""Modelos de usuarios y vehiculos."""

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models

from shared.domain.enums import EstadoCuenta


class Usuario(AbstractUser):
    estado_cuenta = models.CharField(
        max_length=20,
        choices=EstadoCuenta.choices,
        default=EstadoCuenta.ACTIVA,
    )
    strikes_no_show = models.PositiveIntegerField(default=0)

    def puede_reservar(self) -> bool:
        return (
            self.estado_cuenta == EstadoCuenta.ACTIVA
            and self.strikes_no_show < settings.UMBRAL_BLOQUEO_NO_SHOW
        )

    def registrar_no_show(self) -> None:
        self.strikes_no_show += 1
        if self.strikes_no_show >= settings.UMBRAL_BLOQUEO_NO_SHOW:
            self.estado_cuenta = EstadoCuenta.BLOQUEADA
        self.save(update_fields=["strikes_no_show", "estado_cuenta"])

    def __str__(self) -> str:
        return self.username


class Vehiculo(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="vehiculos",
    )
    placa = models.CharField(max_length=12, unique=True)
    tipo_conector = models.CharField(max_length=30)
    capacidad_kwh = models.DecimalField(max_digits=8, decimal_places=2)

    def es_compatible(self, conectores_soportados: list[str]) -> bool:
        return self.tipo_conector in conectores_soportados

    def __str__(self) -> str:
        return self.placa

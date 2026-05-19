"""Modelos de usuarios, vehiculos y metodos de pago."""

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

    def __str__(self) -> str:
        return self.placa


class MetodoPago(models.Model):
    TIPO_TARJETA = "TARJETA"
    TIPO_PSE = "PSE"
    TIPO_NEQUI = "NEQUI"
    TIPO_CHOICES = [
        (TIPO_TARJETA, "Tarjeta"),
        (TIPO_PSE, "PSE"),
        (TIPO_NEQUI, "Nequi"),
    ]

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="metodos_pago",
    )
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default=TIPO_TARJETA)
    alias = models.CharField(max_length=60, blank=True)
    last4 = models.CharField(max_length=4, blank=True)
    token_pasarela = models.CharField(max_length=128, blank=True)
    es_principal = models.BooleanField(default=False)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-es_principal", "-creado_en"]

    def __str__(self) -> str:
        suffix = f" ····{self.last4}" if self.last4 else ""
        return f"{self.get_tipo_display()}{suffix}"

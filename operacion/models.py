"""Modelos de operacion (estaciones, cargadores y sesiones)."""

from django.db import models
from django.utils import timezone

from shared.domain.enums import EstadoCargador, EstadoSesion


class Estacion(models.Model):
    nombre = models.CharField(max_length=120)
    ubicacion = models.CharField(max_length=255)
    horario = models.CharField(max_length=32, default="00:00-23:59")
    operador = models.CharField(max_length=120)
    activa = models.BooleanField(default=True)
    latitud = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitud = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    def __str__(self) -> str:
        return self.nombre


class Cargador(models.Model):
    estacion = models.ForeignKey(
        Estacion,
        on_delete=models.CASCADE,
        related_name="cargadores",
    )
    potencia_kw = models.DecimalField(max_digits=8, decimal_places=2)
    tipos_conector = models.JSONField(default=list)
    estado = models.CharField(
        max_length=20,
        choices=EstadoCargador.choices,
        default=EstadoCargador.DISPONIBLE,
    )

    def __str__(self) -> str:
        return f"{self.estacion.nombre} - {self.pk}"


class SesionCarga(models.Model):
    reserva = models.OneToOneField(
        "reservas.Reserva",
        on_delete=models.CASCADE,
        related_name="sesion_carga",
    )
    inicio_real = models.DateTimeField(default=timezone.now)
    fin_carga_real = models.DateTimeField(null=True, blank=True)
    liberado_en = models.DateTimeField(null=True, blank=True)
    kwh_consumidos = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    estado = models.CharField(
        max_length=20,
        choices=EstadoSesion.choices,
        default=EstadoSesion.INICIADA,
    )

    def __str__(self) -> str:
        return f"Sesion {self.pk} - Reserva {self.reserva_id}"

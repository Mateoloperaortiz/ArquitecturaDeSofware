"""Modelos de operacion (estaciones, cargadores y sesiones)."""

from datetime import datetime
from typing import Optional

from django.apps import apps
from django.db import models
from django.utils import timezone

from shared.domain.enums import EstadoCargador, EstadoReserva, EstadoSesion
from shared.domain.exceptions import ValidationError
from shared.utils.money import decimalize


class Estacion(models.Model):
    nombre = models.CharField(max_length=120)
    ubicacion = models.CharField(max_length=255)
    horario = models.CharField(max_length=32, default="00:00-23:59")
    operador = models.CharField(max_length=120)
    activa = models.BooleanField(default=True)

    def esta_abierta(self, fecha_hora: datetime) -> bool:
        if not self.activa:
            return False
        try:
            apertura_raw, cierre_raw = self.horario.split("-")
            apertura = datetime.strptime(apertura_raw.strip(), "%H:%M").time()
            cierre = datetime.strptime(cierre_raw.strip(), "%H:%M").time()
        except ValueError:
            return self.activa
        hora = timezone.localtime(fecha_hora).time()
        return apertura <= hora <= cierre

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

    def verificar_disponibilidad(self, inicio: datetime, fin: datetime) -> bool:
        if self.estado != EstadoCargador.DISPONIBLE:
            return False
        Reserva = apps.get_model("reservas", "Reserva")
        estados_ocupantes = [
            EstadoReserva.PENDIENTE,
            EstadoReserva.CONFIRMADA,
            EstadoReserva.CHECKED_IN,
        ]
        existe_solapamiento = Reserva.objects.filter(
            cargador_id=self.pk,
            estado__in=estados_ocupantes,
            ventana_inicio__lt=fin,
            ventana_fin__gt=inicio,
        ).exists()
        return not existe_solapamiento

    def marcar_fuera_servicio(self) -> None:
        self.estado = EstadoCargador.FUERA_SERVICIO
        self.save(update_fields=["estado"])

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

    def iniciar(self) -> None:
        if self.estado != EstadoSesion.INICIADA:
            raise ValidationError("La sesion no puede iniciarse en el estado actual")
        self.inicio_real = timezone.now()
        self.save(update_fields=["inicio_real"])

    def finalizar(self, kwh: object, liberado_en: Optional[datetime] = None) -> None:
        if self.estado != EstadoSesion.INICIADA:
            raise ValidationError("Solo una sesion iniciada puede finalizarse")
        fin = timezone.now()
        self.fin_carga_real = fin
        self.liberado_en = liberado_en or fin
        self.kwh_consumidos = decimalize(kwh)
        self.estado = EstadoSesion.FINALIZADA
        self.save(
            update_fields=[
                "fin_carga_real",
                "liberado_en",
                "kwh_consumidos",
                "estado",
            ]
        )

    def __str__(self) -> str:
        return f"Sesion {self.pk} - Reserva {self.reserva_id}"

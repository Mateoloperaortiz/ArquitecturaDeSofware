"""Modelo de cobros."""

from django.db import models

from shared.domain.enums import EstadoCobro, TipoCobro, TipoReferencia
from shared.domain.exceptions import ValidationError


class Cobro(models.Model):
    referencia_tipo = models.CharField(max_length=20, choices=TipoReferencia.choices)
    referencia_id = models.PositiveBigIntegerField()
    tipo = models.CharField(max_length=20, choices=TipoCobro.choices)
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    estado = models.CharField(
        max_length=20,
        choices=EstadoCobro.choices,
        default=EstadoCobro.PENDIENTE,
    )
    transaccion_id = models.CharField(max_length=128, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["referencia_tipo", "referencia_id"]),
            models.Index(fields=["tipo"]),
        ]

    def marcar_autorizado(self, transaccion_id: str) -> None:
        self.transaccion_id = transaccion_id
        self.estado = EstadoCobro.AUTORIZADO
        self.save(update_fields=["transaccion_id", "estado"])

    def capturar(self) -> None:
        if self.estado != EstadoCobro.AUTORIZADO:
            raise ValidationError("Solo un cobro autorizado puede capturarse")
        self.estado = EstadoCobro.CAPTURADO
        self.save(update_fields=["estado"])

    def reembolsar(self) -> None:
        if self.estado != EstadoCobro.CAPTURADO:
            raise ValidationError("Solo un cobro capturado puede reembolsarse")
        self.estado = EstadoCobro.REEMBOLSADO
        self.save(update_fields=["estado"])

    def marcar_fallido(self) -> None:
        self.estado = EstadoCobro.FALLIDO
        self.save(update_fields=["estado"])

    def __str__(self) -> str:
        return f"Cobro {self.pk} - {self.tipo} - {self.estado}"

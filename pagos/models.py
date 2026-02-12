"""Modelo de cobros."""

from django.db import models

from shared.domain.enums import EstadoCobro, TipoCobro, TipoReferencia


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

    def __str__(self) -> str:
        return f"Cobro {self.pk} - {self.tipo} - {self.estado}"

"""Servicio de aplicacion para cobros."""

from decimal import Decimal
from typing import Optional

from pagos.infra.pasarela import PasarelaPago
from pagos.models import Cobro
from shared.utils.money import decimalize


class CobroService:
    def __init__(self, pasarela: PasarelaPago):
        self._pasarela = pasarela

    def listar_cobros(
        self,
        referencia_tipo: Optional[str] = None,
        referencia_id: Optional[int] = None,
    ):
        cobros = Cobro.objects.all().order_by("id")
        if referencia_tipo:
            cobros = cobros.filter(referencia_tipo=referencia_tipo)
        if referencia_id is not None:
            cobros = cobros.filter(referencia_id=referencia_id)
        return cobros

    def generar_cobro(
        self,
        referencia_tipo: str,
        referencia_id: int,
        tipo: str,
        monto: Decimal,
        capturar: bool = False,
    ) -> Cobro:
        cobro = Cobro.objects.create(
            referencia_tipo=referencia_tipo,
            referencia_id=referencia_id,
            tipo=tipo,
            monto=decimalize(monto),
        )
        transaccion_id = self._pasarela.autorizar(
            float(cobro.monto), f"{referencia_tipo}:{referencia_id}:{tipo}"
        )
        cobro.marcar_autorizado(transaccion_id)
        if capturar:
            self.capturar_cobro(cobro)
        return cobro

    def capturar_cobro(self, cobro: Cobro) -> Cobro:
        self._pasarela.capturar(cobro.transaccion_id)
        cobro.capturar()
        return cobro

    def reembolsar_cobro(self, cobro: Cobro) -> Cobro:
        self._pasarela.reembolsar(cobro.transaccion_id)
        cobro.reembolsar()
        return cobro

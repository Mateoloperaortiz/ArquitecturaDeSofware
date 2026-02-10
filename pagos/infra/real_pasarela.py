"""Stub de pasarela real para futura integracion."""

from pagos.infra.pasarela import PasarelaPago


class RealPasarelaPago(PasarelaPago):
    def autorizar(self, monto: float, referencia: str) -> str:
        return f"real-{hash((monto, referencia))}"

    def capturar(self, transaccion_id: str) -> None:
        return None

    def reembolsar(self, transaccion_id: str) -> None:
        return None

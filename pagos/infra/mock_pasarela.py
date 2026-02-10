"""Implementacion mock para ambientes locales."""

import uuid

from pagos.infra.pasarela import PasarelaPago


class MockPasarelaPago(PasarelaPago):
    def autorizar(self, monto: float, referencia: str) -> str:
        return f"mock-{uuid.uuid4().hex}"

    def capturar(self, transaccion_id: str) -> None:
        return None

    def reembolsar(self, transaccion_id: str) -> None:
        return None

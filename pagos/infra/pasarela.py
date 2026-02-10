"""Contrato para pasarelas de pago."""

from abc import ABC, abstractmethod


class PasarelaPago(ABC):
    @abstractmethod
    def autorizar(self, monto: float, referencia: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def capturar(self, transaccion_id: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def reembolsar(self, transaccion_id: str) -> None:
        raise NotImplementedError

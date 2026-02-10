"""Contenedor simple de dependencias para servicios."""

from operacion.application.sesion_carga_service import SesionCargaService
from pagos.application.cobro_service import CobroService
from pagos.infra.factory import PaymentGatewayFactory
from reservas.application.reserva_service import ReservaService


def get_cobro_service() -> CobroService:
    return CobroService(pasarela=PaymentGatewayFactory.crear())


def get_reserva_service() -> ReservaService:
    return ReservaService(cobro_service=get_cobro_service())


def get_sesion_service() -> SesionCargaService:
    return SesionCargaService(cobro_service=get_cobro_service())

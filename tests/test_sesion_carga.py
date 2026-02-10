from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from operacion.application.sesion_carga_service import SesionCargaService
from pagos.application.cobro_service import CobroService
from pagos.infra.mock_pasarela import MockPasarelaPago
from reservas.application.reserva_service import ReservaService
from shared.domain.enums import TipoCobro
from usuarios.models import Usuario, Vehiculo
from operacion.models import Cargador, Estacion


class SesionCargaTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(username="cami", password="test12345")
        self.vehiculo = Vehiculo.objects.create(
            usuario=self.usuario,
            placa="CCC003",
            tipo_conector="CCS2",
            capacidad_kwh="70.00",
        )
        self.estacion = Estacion.objects.create(
            nombre="Terminal Sur",
            ubicacion="Cali",
            horario="00:00-23:59",
            operador="CargaYA",
            activa=True,
        )
        self.cargador = Cargador.objects.create(
            estacion=self.estacion,
            potencia_kw="90.00",
            tipos_conector=["CCS2"],
        )
        cobro_service = CobroService(MockPasarelaPago())
        self.reserva_service = ReservaService(cobro_service=cobro_service)
        self.sesion_service = SesionCargaService(cobro_service=cobro_service)

    def test_finalizar_sesion_genera_cobro_energia_e_idle(self):
        inicio = timezone.now() + timedelta(hours=4)
        fin = inicio + timedelta(hours=1)
        reserva = self.reserva_service.crear_reserva(
            usuario_id=self.usuario.id,
            vehiculo_id=self.vehiculo.id,
            cargador_id=self.cargador.id,
            ventana_inicio=inicio,
            ventana_fin=fin,
        )
        reserva = self.reserva_service.confirmar_reserva(reserva.id)
        reserva = self.reserva_service.registrar_check_in(reserva.id, reserva.token_check_in)

        sesion = self.sesion_service.iniciar_sesion(reserva.id)
        _, cobros = self.sesion_service.finalizar_sesion(
            sesion.id,
            kwh_consumidos=Decimal("12.50"),
            liberado_en=timezone.now() + timedelta(minutes=20),
        )

        tipos = {c.tipo for c in cobros}
        self.assertIn(TipoCobro.ENERGIA, tipos)
        self.assertIn(TipoCobro.IDLE, tipos)

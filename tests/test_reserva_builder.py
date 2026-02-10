from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from pagos.application.cobro_service import CobroService
from pagos.infra.mock_pasarela import MockPasarelaPago
from reservas.application.reserva_service import ReservaService
from shared.domain.enums import EstadoReserva
from shared.domain.exceptions import ValidationError
from usuarios.models import Usuario, Vehiculo
from operacion.models import Cargador, Estacion


class ReservaBuilderTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(username="ana", password="test12345")
        self.vehiculo = Vehiculo.objects.create(
            usuario=self.usuario,
            placa="AAA001",
            tipo_conector="CCS2",
            capacidad_kwh="64.00",
        )
        self.estacion = Estacion.objects.create(
            nombre="Mall Norte",
            ubicacion="Medellin",
            horario="00:00-23:59",
            operador="CargaYA",
            activa=True,
        )
        self.cargador = Cargador.objects.create(
            estacion=self.estacion,
            potencia_kw="120.00",
            tipos_conector=["CCS2", "Tipo2"],
        )
        self.service = ReservaService(cobro_service=CobroService(MockPasarelaPago()))

    def test_crea_reserva_valida(self):
        inicio = timezone.now() + timedelta(hours=2)
        fin = inicio + timedelta(hours=1)

        reserva = self.service.crear_reserva(
            usuario_id=self.usuario.id,
            vehiculo_id=self.vehiculo.id,
            cargador_id=self.cargador.id,
            ventana_inicio=inicio,
            ventana_fin=fin,
        )

        self.assertEqual(reserva.estado, EstadoReserva.PENDIENTE)
        self.assertEqual(reserva.usuario_id, self.usuario.id)

    def test_rechaza_solapamiento(self):
        inicio = timezone.now() + timedelta(hours=3)
        fin = inicio + timedelta(hours=1)

        self.service.crear_reserva(
            usuario_id=self.usuario.id,
            vehiculo_id=self.vehiculo.id,
            cargador_id=self.cargador.id,
            ventana_inicio=inicio,
            ventana_fin=fin,
        )

        with self.assertRaises(ValidationError):
            self.service.crear_reserva(
                usuario_id=self.usuario.id,
                vehiculo_id=self.vehiculo.id,
                cargador_id=self.cargador.id,
                ventana_inicio=inicio + timedelta(minutes=30),
                ventana_fin=fin + timedelta(minutes=30),
            )

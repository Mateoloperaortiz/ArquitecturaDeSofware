from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from pagos.models import Cobro
from reservas.models import Reserva
from shared.domain.enums import EstadoCobro, EstadoReserva, TipoCobro
from usuarios.models import Usuario, Vehiculo
from operacion.models import Cargador, Estacion


class NoShowTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(username="lina", password="test12345")
        self.vehiculo = Vehiculo.objects.create(
            usuario=self.usuario,
            placa="BBB002",
            tipo_conector="CCS2",
            capacidad_kwh="58.00",
        )
        self.estacion = Estacion.objects.create(
            nombre="Parque Centro",
            ubicacion="Bogota",
            horario="00:00-23:59",
            operador="CargaYA",
            activa=True,
        )
        self.cargador = Cargador.objects.create(
            estacion=self.estacion,
            potencia_kw="60.00",
            tipos_conector=["CCS2"],
        )

    def test_procesa_no_show_y_cobra_penalidad(self):
        inicio = timezone.now() - timedelta(hours=2)
        reserva = Reserva.objects.create(
            usuario=self.usuario,
            vehiculo=self.vehiculo,
            cargador=self.cargador,
            ventana_inicio=inicio,
            ventana_fin=inicio + timedelta(hours=1),
            estado=EstadoReserva.CONFIRMADA,
            gracia_minutos=10,
        )

        call_command("procesar_no_show")

        reserva.refresh_from_db()
        self.usuario.refresh_from_db()
        cobro = Cobro.objects.get(referencia_tipo="RESERVA", referencia_id=reserva.id, tipo=TipoCobro.NO_SHOW)

        self.assertEqual(reserva.estado, EstadoReserva.NO_SHOW)
        self.assertEqual(self.usuario.strikes_no_show, 1)
        self.assertEqual(cobro.estado, EstadoCobro.CAPTURADO)

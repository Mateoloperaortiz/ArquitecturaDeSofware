from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from operacion.models import Cargador, Estacion
from usuarios.models import Vehiculo


class SeedDemoDataTests(TestCase):
    def test_seed_demo_data_crea_y_actualiza_sin_duplicar(self):
        call_command("seed_demo_data")

        user_model = get_user_model()
        usuario = user_model.objects.get(username="demo_cargaya")
        vehiculo = Vehiculo.objects.get(placa="DEMO2026")
        estacion = Estacion.objects.get(
            nombre="CargaYA El Tesoro",
            operador="CargaYA",
        )
        cargador = Cargador.objects.filter(estacion=estacion).first()
        self.assertIsNotNone(cargador)

        first_ids = (usuario.id, vehiculo.id, estacion.id, cargador.id)

        call_command("seed_demo_data")

        usuario.refresh_from_db()
        vehiculo.refresh_from_db()
        estacion.refresh_from_db()
        cargador.refresh_from_db()

        second_ids = (usuario.id, vehiculo.id, estacion.id, cargador.id)

        self.assertEqual(first_ids, second_ids)
        self.assertEqual(user_model.objects.filter(username="demo_cargaya").count(), 1)
        self.assertEqual(Vehiculo.objects.filter(placa="DEMO2026").count(), 1)
        self.assertEqual(Estacion.objects.filter(operador="CargaYA").count(), 10)
        self.assertGreaterEqual(Cargador.objects.count(), 25)

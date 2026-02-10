from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from usuarios.models import Usuario, Vehiculo
from operacion.models import Cargador, Estacion


class ApiFlujoReservaTests(APITestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(username="apiuser", password="test12345")
        self.vehiculo = Vehiculo.objects.create(
            usuario=self.usuario,
            placa="DDD004",
            tipo_conector="CCS2",
            capacidad_kwh="50.00",
        )
        self.estacion = Estacion.objects.create(
            nombre="Centro Comercial",
            ubicacion="Barranquilla",
            horario="00:00-23:59",
            operador="CargaYA",
            activa=True,
        )
        self.cargador = Cargador.objects.create(
            estacion=self.estacion,
            potencia_kw="80.00",
            tipos_conector=["CCS2"],
        )

    def test_flujo_reserva_checkin_sesion_finalizar(self):
        inicio = timezone.now() + timedelta(hours=5)
        fin = inicio + timedelta(hours=1)

        disponibilidad = self.client.get(
            "/api/v1/disponibilidad",
            {
                "inicio": inicio.isoformat(),
                "fin": fin.isoformat(),
                "estacion_id": self.estacion.id,
                "tipo_conector": "CCS2",
            },
        )
        self.assertEqual(disponibilidad.status_code, 200)
        self.assertEqual(len(disponibilidad.json()), 1)

        crear = self.client.post(
            "/api/v1/reservas",
            {
                "usuario_id": self.usuario.id,
                "vehiculo_id": self.vehiculo.id,
                "cargador_id": self.cargador.id,
                "ventana_inicio": inicio.isoformat(),
                "ventana_fin": fin.isoformat(),
            },
            format="json",
        )
        self.assertEqual(crear.status_code, 201)
        reserva_id = crear.json()["id"]
        token = crear.json()["token_check_in"]

        confirmar = self.client.post(f"/api/v1/reservas/{reserva_id}/confirmar", {}, format="json")
        self.assertEqual(confirmar.status_code, 200)

        check_in = self.client.post(
            f"/api/v1/reservas/{reserva_id}/check-in",
            {"token_check_in": token},
            format="json",
        )
        self.assertEqual(check_in.status_code, 200)

        iniciar = self.client.post("/api/v1/sesiones/iniciar", {"reserva_id": reserva_id}, format="json")
        self.assertEqual(iniciar.status_code, 201)
        sesion_id = iniciar.json()["id"]

        finalizar = self.client.post(
            f"/api/v1/sesiones/{sesion_id}/finalizar",
            {
                "kwh_consumidos": "9.50",
                "liberado_en": (timezone.now() + timedelta(minutes=20)).isoformat(),
            },
            format="json",
        )
        self.assertEqual(finalizar.status_code, 200)
        self.assertGreaterEqual(len(finalizar.json()["cobros"]), 1)

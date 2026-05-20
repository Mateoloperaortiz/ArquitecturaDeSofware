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
        self.cargador_tipo2 = Cargador.objects.create(
            estacion=self.estacion,
            potencia_kw="22.00",
            tipos_conector=["Tipo2"],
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

    def test_disponibilidad_filtra_conector_incompatible(self):
        inicio = timezone.now() + timedelta(hours=4)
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
        ids = {cargador["id"] for cargador in disponibilidad.json()}
        self.assertIn(self.cargador.id, ids)
        self.assertNotIn(self.cargador_tipo2.id, ids)

    def test_reserva_solapada_retorna_409(self):
        inicio = timezone.now() + timedelta(hours=6)
        fin = inicio + timedelta(hours=1)
        payload = {
            "usuario_id": self.usuario.id,
            "vehiculo_id": self.vehiculo.id,
            "cargador_id": self.cargador.id,
            "ventana_inicio": inicio.isoformat(),
            "ventana_fin": fin.isoformat(),
        }
        primera = self.client.post("/api/v1/reservas", payload, format="json")
        self.assertEqual(primera.status_code, 201)

        segunda = self.client.post("/api/v1/reservas", payload, format="json")
        self.assertEqual(segunda.status_code, 409)

    def test_confirmar_reserva_inexistente_retorna_404(self):
        resp = self.client.post("/api/v1/reservas/99999/confirmar", {}, format="json")
        self.assertEqual(resp.status_code, 404)

    def test_confirmar_reserva_ya_confirmada_retorna_409(self):
        inicio = timezone.now() + timedelta(hours=7)
        fin = inicio + timedelta(hours=1)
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

        primera = self.client.post(f"/api/v1/reservas/{reserva_id}/confirmar", {}, format="json")
        self.assertEqual(primera.status_code, 200)

        segunda = self.client.post(f"/api/v1/reservas/{reserva_id}/confirmar", {}, format="json")
        self.assertEqual(segunda.status_code, 409)

    def test_disponibilidad_rango_invalido_retorna_400(self):
        inicio = timezone.now() + timedelta(hours=2)
        fin = inicio - timedelta(minutes=30)

        disponibilidad = self.client.get(
            "/api/v1/disponibilidad",
            {
                "inicio": inicio.isoformat(),
                "fin": fin.isoformat(),
                "estacion_id": self.estacion.id,
                "tipo_conector": "CCS2",
            },
        )

        self.assertEqual(disponibilidad.status_code, 400)

    def test_finalizar_sesion_con_liberado_en_invalido_retorna_400(self):
        inicio = timezone.now() + timedelta(hours=8)
        fin = inicio + timedelta(hours=1)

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
                "kwh_consumidos": "7.00",
                "liberado_en": (timezone.now() - timedelta(hours=2)).isoformat(),
            },
            format="json",
        )
        self.assertEqual(finalizar.status_code, 400)

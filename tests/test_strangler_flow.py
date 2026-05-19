"""Flujo end-to-end del patrón Strangler: BFF Django → usuarios_service y reservas_service → usuarios_service.

Estos tests validan que el último ORM cruzado (incremento de strikes desde reservas)
fue migrado al microservicio de usuarios. Corren in-process con SERVICE_PROXY_ENABLED=False.
"""

from datetime import timedelta

from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from operacion.models import Cargador, Estacion
from reservas.models import Reserva
from services.reservas_service.handlers import process_no_show_overdue
from services.usuarios_service.auth import issue_token_pair
from shared.domain.enums import EstadoCuenta, EstadoReserva
from usuarios.models import Usuario, Vehiculo


class StranglerCuentaBFFTests(APITestCase):
    def test_get_cuenta_bff_pasa_por_usuarios_service_handler(self):
        user = Usuario.objects.create_user(username="strangler", password="x12345", email="s@test.com")
        tokens = issue_token_pair(user)

        response = self.client.get(
            "/api/v1/cuenta",
            HTTP_AUTHORIZATION=f"Bearer {tokens['access_token']}",
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["username"], "strangler")
        self.assertEqual(payload["email"], "s@test.com")

    def test_endpoint_usuarios_me_es_alias_de_cuenta(self):
        user = Usuario.objects.create_user(username="alias", password="x12345")
        tokens = issue_token_pair(user)

        response = self.client.get(
            "/api/v1/usuarios/me",
            HTTP_AUTHORIZATION=f"Bearer {tokens['access_token']}",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["username"], "alias")


class StranglerNoShowTests(APITestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(username="late", password="x12345")
        self.vehiculo = Vehiculo.objects.create(
            usuario=self.usuario,
            placa="ZZZ999",
            tipo_conector="CCS2",
            capacidad_kwh="50.00",
        )
        self.estacion = Estacion.objects.create(
            nombre="Estación Strangler",
            ubicacion="Medellin",
            horario="00:00-23:59",
            operador="CargaYA",
            activa=True,
        )
        self.cargador = Cargador.objects.create(
            estacion=self.estacion,
            potencia_kw="50.00",
            tipos_conector=["CCS2"],
        )

    def test_no_show_incrementa_strikes_via_usuarios_service(self):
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

        process_no_show_overdue()

        reserva.refresh_from_db()
        self.usuario.refresh_from_db()
        self.assertEqual(reserva.estado, EstadoReserva.NO_SHOW)
        self.assertEqual(self.usuario.strikes_no_show, 1)

    @override_settings(UMBRAL_BLOQUEO_NO_SHOW=1)
    def test_no_show_bloquea_cuenta_al_alcanzar_umbral(self):
        inicio = timezone.now() - timedelta(hours=2)
        Reserva.objects.create(
            usuario=self.usuario,
            vehiculo=self.vehiculo,
            cargador=self.cargador,
            ventana_inicio=inicio,
            ventana_fin=inicio + timedelta(hours=1),
            estado=EstadoReserva.CONFIRMADA,
            gracia_minutos=10,
        )

        process_no_show_overdue()

        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.estado_cuenta, EstadoCuenta.BLOQUEADA)

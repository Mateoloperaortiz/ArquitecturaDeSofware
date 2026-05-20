import json
import re

from django.test import RequestFactory, TestCase

from shared.views import home
from usuarios.models import Usuario, Vehiculo


class HomeViewTests(TestCase):
    def test_home_renderiza_panel(self):
        request = RequestFactory().get("/")
        request.LANGUAGE_CODE = "es-co"
        response = home(request)

        self.assertEqual(response.status_code, 200)
        self.assertIn("CargaYA", response.content.decode("utf-8"))
        self.assertIn("app-config", response.content.decode("utf-8"))

    def test_home_config_incluye_vehiculo_demo_activo(self):
        usuario = Usuario.objects.create_user(username="demo_cargaya", password="DemoCargaYA123!")
        Vehiculo.objects.create(
            usuario=usuario,
            placa="DEMO2026",
            tipo_conector="CCS2",
            capacidad_kwh="64.00",
        )
        request = RequestFactory().get("/")
        request.LANGUAGE_CODE = "es-co"

        response = home(request)

        html = response.content.decode("utf-8")
        match = re.search(r'<script id="app-config" type="application/json">(.*?)</script>', html, re.S)
        self.assertIsNotNone(match)
        config = json.loads(match.group(1))
        self.assertEqual(config["account"]["username"], "demo_cargaya")
        self.assertEqual(config["account"]["vehiculo_activo"]["tipo_conector"], "CCS2")

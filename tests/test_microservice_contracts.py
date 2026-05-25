from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APITestCase

from services.integraciones_service.adapters import OpenChargeMapAdapter
from services.integraciones_service.handlers import handle_ally, handle_open_charge_map


class FakeAllyAdapter:
    configured = True

    def fetch_summary(self):
        return {
            "source": "ally-service",
            "available": True,
            "team": "Equipo QA",
            "summary": {"reservas_disponibles": 7},
        }


class FakeOpenChargeMapAdapter:
    configured = True

    def fetch_stations(self, *, lat, lng, distance, max_results):
        return [
            {
                "id": 101,
                "name": "Carga externa",
                "address": "Medellin",
                "latitud": float(lat),
                "longitud": float(lng),
                "operator": "Open Charge Map",
                "connectors": [{"type": "CCS2", "power_kw": 50}],
            }
        ]


class MicroserviceContractsTests(APITestCase):
    def setUp(self):
        call_command("seed_demo_data")

    def test_estaciones_endpoint_expone_coordenadas_y_cargadores(self):
        response = self.client.get("/api/v1/estaciones")

        self.assertEqual(response.status_code, 200)
        estaciones = response.json()
        self.assertGreaterEqual(len(estaciones), 1)
        primera = estaciones[0]
        self.assertIn("latitud", primera)
        self.assertIn("longitud", primera)
        self.assertIn("cargadores", primera)

    def test_system_info_endpoint_expone_servicios_y_despliegue(self):
        response = self.client.get("/api/v1/system-info")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["system"], "CargaYA")
        self.assertIn("services", payload)
        self.assertIn("deployment", payload)
        self.assertIn("architecture", payload)
        self.assertIn("generated_at", payload)
        service_names = {service["name"] for service in payload["services"]}
        self.assertSetEqual(
            service_names,
            {
                "web-bff",
                "reservas-service",
                "operacion-service",
                "pagos-service",
                "integraciones-service",
                "usuarios-service",
            },
        )
        self.assertEqual(payload["architecture"]["django_role"], "web-bff-ui-admin")
        self.assertGreaterEqual(payload["architecture"]["business_api_migration_percentage"], 70)
        self.assertEqual(payload["architecture"]["microservices_count"], 5)
        self.assertEqual(payload["architecture"]["database_strategy"], "shared-postgres-transition")

    def test_integracion_aliado_retorna_mock_resiliente_sin_url(self):
        response = self.client.get("/api/v1/integraciones/aliado")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["source"], "ally-service")
        self.assertIn("available", payload)
        self.assertIn("team", payload)
        self.assertIn("summary", payload)

    def test_open_charge_map_sin_api_key_retorna_contrato_vacio(self):
        response = self.client.get("/api/v1/integraciones/open-charge-map")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["source"], "open-charge-map")
        self.assertTrue(payload["configuration_required"])
        self.assertIn("count", payload)
        self.assertIn("stations", payload)

    def test_integracion_aliado_usa_adapter_inyectado(self):
        payload, http_status = handle_ally(adapter=FakeAllyAdapter())

        self.assertEqual(http_status, 200)
        self.assertTrue(payload["available"])
        self.assertEqual(payload["team"], "Equipo QA")
        self.assertEqual(payload["summary"]["reservas_disponibles"], 7)

    def test_open_charge_map_usa_adapter_inyectado(self):
        payload, http_status = handle_open_charge_map(
            {"latitud": "6.2442", "longitud": "-75.5812"},
            adapter=FakeOpenChargeMapAdapter(),
        )

        self.assertEqual(http_status, 200)
        self.assertTrue(payload["available"])
        self.assertFalse(payload["configuration_required"])
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["stations"][0]["connectors"][0]["type"], "CCS2")

    def test_open_charge_map_adapter_normaliza_respuesta_externa(self):
        item = {
            "ID": 202,
            "AddressInfo": {
                "Title": "Punto externo",
                "AddressLine1": "Calle 10",
                "Latitude": 6.2,
                "Longitude": -75.5,
            },
            "OperatorInfo": {"Title": "Operador externo"},
            "Connections": [{"ConnectionType": {"Title": "Tipo 2"}, "PowerKW": 22}],
        }

        payload = OpenChargeMapAdapter(
            base_url="https://api.openchargemap.io/v3/poi/",
            api_key="test",
            timeout=1,
        )._normalize_station(item)

        self.assertEqual(payload["id"], 202)
        self.assertEqual(payload["name"], "Punto externo")
        self.assertEqual(payload["connectors"][0]["power_kw"], 22)


class AsyncTasksSmokeTests(TestCase):
    def setUp(self):
        call_command("seed_demo_data")

    def test_generate_operational_report_resume_metricas(self):
        from shared.tasks import generate_operational_report

        payload = generate_operational_report()

        self.assertIn("usuarios", payload)
        self.assertIn("estaciones", payload)
        self.assertIn("cargadores", payload)

"""Tests del microservicio de usuarios (registro, login, JWT, vehiculos, métodos de pago)."""

from rest_framework.test import APITestCase

from services.usuarios_service.auth import decode_token, issue_token_pair
from services.usuarios_service.handlers import (
    handle_internal_increment_strike,
    handle_internal_user_detail,
    handle_login,
    handle_me,
    handle_metodo_pago_create,
    handle_metodos_pago_list,
    handle_refresh,
    handle_registro,
    handle_vehiculo_create,
    handle_vehiculo_delete,
    handle_vehiculos_list,
)
from shared.domain.enums import EstadoCuenta
from usuarios.models import Usuario


class _FakeRequest:
    """Sustituto ligero de un request DRF con header Authorization."""

    def __init__(self, token: str | None = None):
        self.headers = {"Authorization": f"Bearer {token}"} if token else {}


class RegistroLoginTests(APITestCase):
    def test_registro_crea_usuario_y_devuelve_jwt(self):
        payload = {
            "username": "ana",
            "email": "ana@example.com",
            "password": "claveSegura1",
            "first_name": "Ana",
        }

        body, status = handle_registro(payload)

        self.assertEqual(status, 201)
        self.assertIn("access_token", body)
        self.assertIn("refresh_token", body)
        self.assertEqual(body["user"]["username"], "ana")
        claims = decode_token(body["access_token"])
        self.assertEqual(claims["scope"], "access")
        self.assertEqual(claims["username"], "ana")

    def test_registro_rechaza_username_duplicado(self):
        Usuario.objects.create_user(username="ana", password="x")
        body, status = handle_registro(
            {"username": "ana", "email": "n@example.com", "password": "claveSegura1"}
        )
        self.assertEqual(status, 400)
        self.assertEqual(body["code"], "validation_error")

    def test_login_valida_credenciales_y_devuelve_jwt(self):
        Usuario.objects.create_user(username="ana", password="x12345")

        body, status = handle_login({"username": "ana", "password": "x12345"})

        self.assertEqual(status, 200)
        self.assertIn("access_token", body)

    def test_login_falla_con_credenciales_invalidas(self):
        Usuario.objects.create_user(username="ana", password="x12345")
        body, status = handle_login({"username": "ana", "password": "wrong"})
        self.assertEqual(status, 401)
        self.assertEqual(body["code"], "invalid_credentials")

    def test_refresh_genera_nuevo_access(self):
        user = Usuario.objects.create_user(username="ana", password="x12345")
        tokens = issue_token_pair(user)

        body, status = handle_refresh({"refresh_token": tokens["refresh_token"]})

        self.assertEqual(status, 200)
        self.assertIn("access_token", body)


class PerfilProtegidoTests(APITestCase):
    def setUp(self):
        self.user = Usuario.objects.create_user(username="ana", password="x12345", email="ana@test.com")
        self.tokens = issue_token_pair(self.user)

    def test_me_requiere_token(self):
        body, status = handle_me(_FakeRequest())
        self.assertEqual(status, 401)
        self.assertEqual(body["code"], "unauthorized")

    def test_me_devuelve_perfil_con_token_valido(self):
        body, status = handle_me(_FakeRequest(self.tokens["access_token"]))
        self.assertEqual(status, 200)
        self.assertEqual(body["username"], "ana")
        self.assertEqual(body["email"], "ana@test.com")

    def test_me_rechaza_token_invalido(self):
        body, status = handle_me(_FakeRequest("token-corrupto"))
        self.assertEqual(status, 401)
        self.assertEqual(body["code"], "invalid_token")


class VehiculosYMetodosPagoTests(APITestCase):
    def setUp(self):
        self.user = Usuario.objects.create_user(username="bob", password="x12345")
        self.tokens = issue_token_pair(self.user)
        self.req = _FakeRequest(self.tokens["access_token"])

    def test_flujo_vehiculo_crear_listar_eliminar(self):
        body, status = handle_vehiculo_create(
            self.req, {"placa": "AAA111", "tipo_conector": "CCS2", "capacidad_kwh": "55.00"}
        )
        self.assertEqual(status, 201)
        vehiculo_id = body["id"]

        body, status = handle_vehiculos_list(self.req)
        self.assertEqual(status, 200)
        self.assertEqual(len(body), 1)
        self.assertEqual(body[0]["placa"], "AAA111")

        body, status = handle_vehiculo_delete(self.req, vehiculo_id)
        self.assertEqual(status, 200)
        body, _ = handle_vehiculos_list(self.req)
        self.assertEqual(body, [])

    def test_metodo_pago_principal_desactiva_otros(self):
        handle_metodo_pago_create(self.req, {"tipo": "TARJETA", "last4": "1111", "es_principal": True})
        handle_metodo_pago_create(self.req, {"tipo": "TARJETA", "last4": "2222", "es_principal": True})

        body, status = handle_metodos_pago_list(self.req)
        self.assertEqual(status, 200)
        principales = [m for m in body if m["es_principal"]]
        self.assertEqual(len(principales), 1)
        self.assertEqual(principales[0]["last4"], "2222")


class HandlersInternosTests(APITestCase):
    def test_incrementar_strike_bloquea_al_alcanzar_umbral(self):
        user = Usuario.objects.create_user(username="x", password="x12345")
        body, status = handle_internal_increment_strike(user.id, umbral_bloqueo=2)
        self.assertEqual(status, 200)
        self.assertEqual(body["strikes_no_show"], 1)
        self.assertEqual(body["estado_cuenta"], EstadoCuenta.ACTIVA)

        body, _ = handle_internal_increment_strike(user.id, umbral_bloqueo=2)
        self.assertEqual(body["strikes_no_show"], 2)
        self.assertEqual(body["estado_cuenta"], EstadoCuenta.BLOQUEADA)

    def test_detalle_interno_retorna_perfil(self):
        user = Usuario.objects.create_user(username="y", password="x12345", email="y@x.com")
        body, status = handle_internal_user_detail(user.id)
        self.assertEqual(status, 200)
        self.assertEqual(body["email"], "y@x.com")

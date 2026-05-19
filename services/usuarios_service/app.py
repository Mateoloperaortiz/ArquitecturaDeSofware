"""App Flask para el servicio de usuarios."""

from services.common.bootstrap import bootstrap_django

bootstrap_django()

from flask import jsonify, request

from django.conf import settings

from services.common.flask_factory import create_service_app
from services.usuarios_service.handlers import (
    handle_internal_increment_strike,
    handle_internal_user_detail,
    handle_login,
    handle_me,
    handle_me_update,
    handle_metodo_pago_create,
    handle_metodo_pago_delete,
    handle_metodos_pago_list,
    handle_refresh,
    handle_registro,
    handle_vehiculo_create,
    handle_vehiculo_delete,
    handle_vehiculos_list,
)

app = create_service_app("usuarios-service")


@app.post("/api/v1/auth/registro")
def registro():
    payload, status = handle_registro(request.get_json(silent=True) or {})
    return jsonify(payload), status


@app.post("/api/v1/auth/login")
def login():
    payload, status = handle_login(request.get_json(silent=True) or {})
    return jsonify(payload), status


@app.post("/api/v1/auth/refresh")
def refresh():
    payload, status = handle_refresh(request.get_json(silent=True) or {})
    return jsonify(payload), status


@app.get("/api/v1/usuarios/me")
def perfil_me():
    payload, status = handle_me(request)
    return jsonify(payload), status


@app.patch("/api/v1/usuarios/me")
def perfil_me_update():
    payload, status = handle_me_update(request, request.get_json(silent=True) or {})
    return jsonify(payload), status


@app.get("/api/v1/usuarios/me/vehiculos")
def vehiculos_list():
    payload, status = handle_vehiculos_list(request)
    return jsonify(payload), status


@app.post("/api/v1/usuarios/me/vehiculos")
def vehiculo_crear():
    payload, status = handle_vehiculo_create(request, request.get_json(silent=True) or {})
    return jsonify(payload), status


@app.delete("/api/v1/usuarios/me/vehiculos/<int:vehiculo_id>")
def vehiculo_eliminar(vehiculo_id: int):
    payload, status = handle_vehiculo_delete(request, vehiculo_id)
    return jsonify(payload), status


@app.get("/api/v1/usuarios/me/metodos-pago")
def metodos_pago_list():
    payload, status = handle_metodos_pago_list(request)
    return jsonify(payload), status


@app.post("/api/v1/usuarios/me/metodos-pago")
def metodo_pago_crear():
    payload, status = handle_metodo_pago_create(request, request.get_json(silent=True) or {})
    return jsonify(payload), status


@app.delete("/api/v1/usuarios/me/metodos-pago/<int:metodo_id>")
def metodo_pago_eliminar(metodo_id: int):
    payload, status = handle_metodo_pago_delete(request, metodo_id)
    return jsonify(payload), status


@app.post("/internal/usuarios/<int:usuario_id>/strikes")
def internal_strike(usuario_id: int):
    payload, status = handle_internal_increment_strike(usuario_id, settings.UMBRAL_BLOQUEO_NO_SHOW)
    return jsonify(payload), status


@app.get("/internal/usuarios/<int:usuario_id>")
def internal_user(usuario_id: int):
    payload, status = handle_internal_user_detail(usuario_id)
    return jsonify(payload), status

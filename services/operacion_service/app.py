"""App Flask para el servicio de operación."""

from services.common.bootstrap import bootstrap_django

bootstrap_django()

from flask import jsonify, request

from services.common.flask_factory import create_service_app
from services.operacion_service.handlers import handle_estaciones_list, handle_sesion_finalizar, handle_sesion_iniciar

app = create_service_app("operacion-service")


@app.get("/api/v1/estaciones")
def listar_estaciones():
    payload, status = handle_estaciones_list()
    return jsonify(payload), status


@app.post("/api/v1/sesiones/iniciar")
def iniciar_sesion():
    payload, status = handle_sesion_iniciar(request.get_json(silent=True) or {})
    return jsonify(payload), status


@app.post("/api/v1/sesiones/<int:sesion_id>/finalizar")
def finalizar_sesion(sesion_id: int):
    payload, status = handle_sesion_finalizar(sesion_id, request.get_json(silent=True) or {})
    return jsonify(payload), status

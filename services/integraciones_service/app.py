"""App Flask para el servicio de integraciones."""

from services.common.bootstrap import bootstrap_django

bootstrap_django()

from flask import jsonify, request

from services.common.flask_factory import create_service_app
from services.integraciones_service.handlers import handle_ally, handle_open_charge_map, handle_system_info

app = create_service_app("integraciones-service")


@app.get("/api/v1/system-info")
def system_info():
    payload, status = handle_system_info()
    return jsonify(payload), status


@app.get("/api/v1/integraciones/aliado")
def aliado():
    payload, status = handle_ally()
    return jsonify(payload), status


@app.get("/api/v1/integraciones/open-charge-map")
def open_charge_map():
    payload, status = handle_open_charge_map(request.args.to_dict())
    return jsonify(payload), status

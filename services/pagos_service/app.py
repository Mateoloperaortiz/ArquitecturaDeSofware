"""App Flask para el servicio de pagos."""

from services.common.bootstrap import bootstrap_django

bootstrap_django()

from flask import jsonify, request

from services.common.flask_factory import create_service_app
from services.pagos_service.handlers import handle_cobro_list, handle_internal_cobro_create

app = create_service_app("pagos-service")


@app.get("/api/v1/cobros")
def listar_cobros():
    payload, status = handle_cobro_list(request.args.to_dict())
    return jsonify(payload), status


@app.post("/internal/cobros")
def crear_cobro_interno():
    payload, status = handle_internal_cobro_create(request.get_json(silent=True) or {})
    return jsonify(payload), status

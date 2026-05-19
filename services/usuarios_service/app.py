"""App Flask para el servicio de usuarios."""

from services.common.bootstrap import bootstrap_django

bootstrap_django()

from flask import jsonify, request

from services.common.flask_factory import create_service_app
from services.usuarios_service.handlers import handle_cuenta

app = create_service_app("usuarios-service")


@app.get("/api/v1/cuenta")
def cuenta():
    payload, status = handle_cuenta(request.args.to_dict())
    return jsonify(payload), status

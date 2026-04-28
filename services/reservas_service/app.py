"""App Flask para el servicio de reservas."""

from services.common.bootstrap import bootstrap_django

bootstrap_django()

from flask import jsonify, request

from services.common.flask_factory import create_service_app
from services.reservas_service.handlers import (
    handle_disponibilidad,
    handle_reserva_cancelar,
    handle_reserva_check_in,
    handle_reserva_confirmar,
    handle_reserva_create,
)

app = create_service_app("reservas-service")


@app.get("/api/v1/disponibilidad")
def disponibilidad():
    payload, status = handle_disponibilidad(request.args.to_dict())
    return jsonify(payload), status


@app.post("/api/v1/reservas")
def crear_reserva():
    payload, status = handle_reserva_create(request.get_json(silent=True) or {})
    return jsonify(payload), status


@app.post("/api/v1/reservas/<int:reserva_id>/confirmar")
def confirmar_reserva(reserva_id: int):
    payload, status = handle_reserva_confirmar(reserva_id)
    return jsonify(payload), status


@app.post("/api/v1/reservas/<int:reserva_id>/check-in")
def registrar_check_in(reserva_id: int):
    payload, status = handle_reserva_check_in(reserva_id, request.get_json(silent=True) or {})
    return jsonify(payload), status


@app.post("/api/v1/reservas/<int:reserva_id>/cancelar")
def cancelar_reserva(reserva_id: int):
    payload, status = handle_reserva_cancelar(reserva_id)
    return jsonify(payload), status

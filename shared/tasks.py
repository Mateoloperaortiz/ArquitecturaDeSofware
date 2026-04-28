"""Tareas Celery para eventos, cache y resiliencia."""

from __future__ import annotations

from celery import shared_task
from django.contrib.auth import get_user_model
from django.utils import timezone

from operacion.models import Cargador, Estacion, SesionCarga
from pagos.models import Cobro
from reservas.models import Reserva
from services.integraciones_service.handlers import handle_ally, handle_open_charge_map
from services.reservas_service.handlers import process_no_show_overdue


@shared_task
def record_domain_event(event_name: str, payload: dict):
    return {
        "event": event_name,
        "payload": payload,
        "processed_at": timezone.now().isoformat(),
    }


@shared_task
def process_no_show_reservations():
    payload, _status = process_no_show_overdue()
    return payload


@shared_task
def warm_external_integrations_cache():
    handle_ally()
    handle_open_charge_map({})
    return {"warmed_at": timezone.now().isoformat()}


@shared_task
def generate_operational_report():
    user_model = get_user_model()
    return {
        "generated_at": timezone.now().isoformat(),
        "usuarios": user_model.objects.count(),
        "estaciones": Estacion.objects.count(),
        "cargadores": Cargador.objects.count(),
        "reservas": Reserva.objects.count(),
        "sesiones": SesionCarga.objects.count(),
        "cobros": Cobro.objects.count(),
    }

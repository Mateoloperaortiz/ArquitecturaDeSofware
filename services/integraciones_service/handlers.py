"""Handlers de integraciones compartidos entre Flask y Django."""

from __future__ import annotations

from datetime import datetime, timezone as dt_timezone

from django.conf import settings
from django.utils.translation import gettext as _

from services.common.cache import cache_get_json, cache_set_json
from services.common.contracts import success
from services.common.http_client import request_json
from services.integraciones_service.adapters import (
    AllyServicePort,
    ChargingStationsPort,
    ExternalIntegrationNotConfigured,
    IntegrationAdapterFactory,
)


def _now_iso() -> str:
    return datetime.now(dt_timezone.utc).isoformat()


def _service_descriptor(name: str, url: str) -> dict:
    status = "unknown"
    try:
        payload, _ = request_json("GET", f"{url}/health", timeout=settings.SERVICE_HEALTH_TIMEOUT, retries=0)
        status = payload.get("status", "ok") if isinstance(payload, dict) else "ok"
    except Exception:
        status = "down"
    return {"name": name, "url": url, "status": status}


def handle_system_info():
    payload = {
        "system": "CargaYA",
        "version": settings.APP_VERSION,
        "services": [
            _service_descriptor("web-bff", "http://web-bff:8000"),
            _service_descriptor("reservas-service", settings.RESERVAS_SERVICE_URL),
            _service_descriptor("operacion-service", settings.OPERACION_SERVICE_URL),
            _service_descriptor("pagos-service", settings.PAGOS_SERVICE_URL),
            _service_descriptor("integraciones-service", settings.INTEGRACIONES_SERVICE_URL),
            _service_descriptor("usuarios-service", settings.USUARIOS_SERVICE_URL),
        ],
        "deployment": {
            "environment": settings.APP_ENV,
            "target": settings.DEPLOYMENT_TARGET,
        },
        "architecture": {
            "style": "hybrid-strangler-microservices",
            "public_business_apis": 13,
            "public_business_apis_in_flask": 13,
            "business_api_migration_percentage": 100,
            "django_role": "web-bff-ui-admin",
            "extracted_contexts": [
                "reservas",
                "operacion",
                "pagos",
                "integraciones",
                "usuarios",
            ],
        },
        "generated_at": _now_iso(),
    }
    return success(payload)


def handle_ally(adapter: AllyServicePort | None = None):
    cache_key = "ally:summary"
    cached = cache_get_json(cache_key)
    adapter = adapter or IntegrationAdapterFactory.ally()
    if adapter.configured:
        try:
            payload = adapter.fetch_summary()
            payload["fetched_at"] = _now_iso()
            cache_set_json(cache_key, payload, settings.ALLY_CACHE_TTL)
            return success(payload)
        except Exception:
            if cached:
                cached["available"] = False
                return success(cached)

    if cached:
        return success(cached)

    payload = {
        "source": "ally-service",
        "available": False,
        "team": _("Pendiente por definir"),
        "summary": _("No hay URL aliada configurada todavía; se muestra respuesta mock resiliente."),
        "fetched_at": _now_iso(),
    }
    cache_set_json(cache_key, payload, settings.ALLY_CACHE_TTL)
    return success(payload)


def handle_open_charge_map(query_params: dict, adapter: ChargingStationsPort | None = None):
    lat = query_params.get("latitud") or query_params.get("latitude") or settings.MAP_DEFAULT_LAT
    lng = query_params.get("longitud") or query_params.get("longitude") or settings.MAP_DEFAULT_LNG
    distance = query_params.get("distance") or 10
    max_results = int(query_params.get("max_results") or 10)
    cache_key = f"ocm:{lat}:{lng}:{distance}:{max_results}"
    cached = cache_get_json(cache_key)
    adapter = adapter or IntegrationAdapterFactory.open_charge_map()

    if not adapter.configured:
        payload = {
            "source": "open-charge-map",
            "available": False,
            "configuration_required": True,
            "count": len(cached["stations"]) if cached else 0,
            "stations": cached["stations"] if cached else [],
        }
        return success(payload)

    try:
        stations = adapter.fetch_stations(
            lat=lat,
            lng=lng,
            distance=distance,
            max_results=max_results,
        )
        payload = {
            "source": "open-charge-map",
            "available": True,
            "configuration_required": False,
            "count": len(stations),
            "stations": stations,
        }
        cache_set_json(cache_key, payload, settings.OPEN_CHARGE_MAP_CACHE_TTL)
        return success(payload)
    except ExternalIntegrationNotConfigured:
        if cached:
            return success(cached)
        return success(
            {
                "source": "open-charge-map",
                "available": False,
                "configuration_required": True,
                "count": 0,
                "stations": [],
            }
        )
    except Exception:
        if cached:
            return success(cached)
        return success(
            {
                "source": "open-charge-map",
                "available": False,
                "configuration_required": False,
                "count": 0,
                "stations": [],
            }
        )

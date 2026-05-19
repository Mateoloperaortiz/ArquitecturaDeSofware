"""Forwarding HTTP entre el web-bff y los microservicios."""

from __future__ import annotations

from django.conf import settings

from services.common.http_client import request_json


SERVICE_URLS = {
    "reservas": settings.RESERVAS_SERVICE_URL,
    "operacion": settings.OPERACION_SERVICE_URL,
    "pagos": settings.PAGOS_SERVICE_URL,
    "integraciones": settings.INTEGRACIONES_SERVICE_URL,
    "usuarios": settings.USUARIOS_SERVICE_URL,
}


def forward_request(
    service_name: str,
    path: str,
    method: str,
    *,
    query_params: dict | None = None,
    json_body: dict | None = None,
    accept_language: str | None = None,
    authorization: str | None = None,
):
    base_url = SERVICE_URLS[service_name].rstrip("/")
    headers = {"Accept-Language": accept_language or "es-co"}
    if authorization:
        headers["Authorization"] = authorization
    return request_json(
        method,
        f"{base_url}{path}",
        params=query_params,
        json_body=json_body,
        headers=headers,
    )

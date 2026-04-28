"""Cliente HTTP resiliente para llamadas internas y externas."""

from __future__ import annotations

import time
from typing import Any

import requests
from django.conf import settings


class ServiceHttpError(Exception):
    def __init__(self, status_code: int, payload: Any):
        super().__init__(f"Error HTTP {status_code}")
        self.status_code = status_code
        self.payload = payload


def _parse_response(response: requests.Response) -> Any:
    content_type = response.headers.get("content-type", "")
    if "application/json" in content_type:
        return response.json()
    return response.text


def request_json(
    method: str,
    url: str,
    *,
    params: dict | None = None,
    json_body: dict | None = None,
    headers: dict | None = None,
    timeout: float | None = None,
    retries: int = 0,
) -> tuple[Any, int]:
    timeout = timeout or settings.INTERNAL_SERVICE_TIMEOUT
    retries = max(retries, 0)
    method_upper = method.upper()

    for attempt in range(retries + 1):
        try:
            response = requests.request(
                method_upper,
                url,
                params=params,
                json=json_body,
                headers=headers,
                timeout=timeout,
            )
            payload = _parse_response(response)
            if not response.ok:
                raise ServiceHttpError(response.status_code, payload)
            return payload, response.status_code
        except requests.RequestException:
            if attempt >= retries or method_upper not in {"GET", "HEAD"}:
                raise
            time.sleep(0.35 * (attempt + 1))
    raise RuntimeError("Se agotaron los reintentos HTTP")

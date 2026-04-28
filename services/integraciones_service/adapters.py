"""Adapters para servicios externos consumidos por CargaYA."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from django.conf import settings
from django.utils.translation import gettext as _

from services.common.http_client import request_json


class ExternalIntegrationError(Exception):
    """Error base de integraciones externas."""


class ExternalIntegrationNotConfigured(ExternalIntegrationError):
    """La integracion no tiene la configuracion minima para ejecutarse."""


class AllyServicePort(Protocol):
    @property
    def configured(self) -> bool:
        ...

    def fetch_summary(self) -> dict[str, Any]:
        ...


class ChargingStationsPort(Protocol):
    @property
    def configured(self) -> bool:
        ...

    def fetch_stations(
        self,
        *,
        lat: str | float,
        lng: str | float,
        distance: str | int | float,
        max_results: int,
    ) -> list[dict[str, Any]]:
        ...


@dataclass(frozen=True)
class AllyServiceAdapter:
    """Adapter del servicio JSON provisto por el equipo aliado."""

    base_url: str
    timeout: float

    @property
    def configured(self) -> bool:
        return bool(self.base_url.strip())

    def fetch_summary(self) -> dict[str, Any]:
        if not self.configured:
            raise ExternalIntegrationNotConfigured("ALLY_BASE_URL no configurado")

        raw_payload, _status = request_json(
            "GET",
            self.base_url.rstrip("/"),
            timeout=self.timeout,
            retries=1,
        )
        if not isinstance(raw_payload, dict):
            raw_payload = {"summary": raw_payload}

        return {
            "source": "ally-service",
            "available": True,
            "team": raw_payload.get("team") or raw_payload.get("name") or _("Equipo aliado"),
            "summary": raw_payload.get("summary") or raw_payload.get("description") or raw_payload,
        }


@dataclass(frozen=True)
class OpenChargeMapAdapter:
    """Adapter de Open Charge Map al contrato interno de estaciones."""

    base_url: str
    api_key: str
    timeout: float

    @property
    def configured(self) -> bool:
        return bool(self.base_url.strip() and self.api_key.strip())

    def fetch_stations(
        self,
        *,
        lat: str | float,
        lng: str | float,
        distance: str | int | float,
        max_results: int,
    ) -> list[dict[str, Any]]:
        if not self.configured:
            raise ExternalIntegrationNotConfigured("OPEN_CHARGE_MAP_API_KEY no configurado")

        params = {
            "output": "json",
            "latitude": lat,
            "longitude": lng,
            "distance": distance,
            "distanceunit": "KM",
            "maxresults": max_results,
            "compact": "true",
            "verbose": "false",
            "key": self.api_key,
        }
        headers = {"X-API-Key": self.api_key}

        raw_payload, _status = request_json(
            "GET",
            self.base_url,
            params=params,
            headers=headers,
            timeout=self.timeout,
            retries=1,
        )
        if not isinstance(raw_payload, list):
            raise ExternalIntegrationError("Respuesta inesperada de Open Charge Map")

        return [self._normalize_station(item) for item in raw_payload]

    @staticmethod
    def _normalize_station(item: dict[str, Any]) -> dict[str, Any]:
        address = item.get("AddressInfo") or {}
        operator = item.get("OperatorInfo") or {}
        connections = item.get("Connections") or []
        return {
            "id": item.get("ID"),
            "name": address.get("Title") or _("Open Charge Map"),
            "address": address.get("AddressLine1") or address.get("Title") or "",
            "latitud": address.get("Latitude"),
            "longitud": address.get("Longitude"),
            "operator": operator.get("Title") or "",
            "connectors": [
                {
                    "type": (connection.get("ConnectionType") or {}).get("Title"),
                    "power_kw": connection.get("PowerKW"),
                }
                for connection in connections
            ],
        }


class IntegrationAdapterFactory:
    """Construye adapters externos desde settings para mantener DIP."""

    @staticmethod
    def ally() -> AllyServicePort:
        return AllyServiceAdapter(
            base_url=settings.ALLY_BASE_URL,
            timeout=settings.ALLY_TIMEOUT,
        )

    @staticmethod
    def open_charge_map() -> ChargingStationsPort:
        return OpenChargeMapAdapter(
            base_url=settings.OPEN_CHARGE_MAP_BASE_URL,
            api_key=settings.OPEN_CHARGE_MAP_API_KEY,
            timeout=settings.OPEN_CHARGE_MAP_TIMEOUT,
        )

"""Sincroniza estaciones reales desde Open Charge Map a la BD."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.core.management.base import BaseCommand

from operacion.models import Cargador, Estacion
from services.integraciones_service.adapters import (
    ChargingStationsPort,
    ExternalIntegrationNotConfigured,
    IntegrationAdapterFactory,
)
from shared.domain.enums import EstadoCargador

DEFAULT_FALLBACK_CHARGERS = (
    {"potencia_kw": Decimal("50.00"), "tipos_conector": ["CCS2", "CHAdeMO"]},
    {"potencia_kw": Decimal("22.00"), "tipos_conector": ["Tipo2", "SAE_J1772"]},
)


class Command(BaseCommand):
    help = "Trae estaciones reales desde Open Charge Map y las persiste como Estacion + Cargador."

    def add_arguments(self, parser):
        parser.add_argument("--lat", type=float, default=None)
        parser.add_argument("--lng", type=float, default=None)
        parser.add_argument("--distance", type=int, default=None)
        parser.add_argument("--max-results", type=int, default=None)

    def handle(self, *args, **options):
        adapter: ChargingStationsPort = IntegrationAdapterFactory.open_charge_map()
        if not adapter.configured:
            self.stdout.write(self.style.WARNING(
                "OPEN_CHARGE_MAP_API_KEY no configurado; omito sync."
            ))
            return

        lat = options.get("lat") or settings.MAP_DEFAULT_LAT
        lng = options.get("lng") or settings.MAP_DEFAULT_LNG
        distance = options.get("distance") or settings.OCM_SYNC_DISTANCE_KM
        max_results = options.get("max_results") or settings.OCM_SYNC_MAX_RESULTS

        try:
            stations = adapter.fetch_stations(
                lat=lat,
                lng=lng,
                distance=distance,
                max_results=max_results,
            )
        except ExternalIntegrationNotConfigured:
            self.stdout.write(self.style.WARNING(
                "Adapter OCM reporta configuracion incompleta; omito sync."
            ))
            return
        except Exception as exc:  # noqa: BLE001
            self.stdout.write(self.style.ERROR(f"Fallo consultando OCM: {exc}"))
            return

        creadas = actualizadas = 0
        for station in stations:
            externo_id = station.get("id")
            if externo_id is None:
                continue
            externo_id = str(externo_id)

            defaults = {
                "nombre": (station.get("name") or "Estacion OCM").strip()[:120],
                "ubicacion": (station.get("address") or station.get("name") or "")[:255],
                "operador": (station.get("operator") or "Open Charge Map")[:120],
                "horario": "00:00-23:59",
                "activa": True,
                "origen": Estacion.ORIGEN_OPEN_CHARGE_MAP,
                "latitud": _to_decimal(station.get("latitud")),
                "longitud": _to_decimal(station.get("longitud")),
            }

            estacion, created = Estacion.objects.update_or_create(
                externo_id=externo_id,
                defaults=defaults,
            )
            if created:
                creadas += 1
            else:
                actualizadas += 1

            _ensure_cargadores(estacion, station.get("connectors") or [])

        self.stdout.write(self.style.SUCCESS(
            f"OCM sync OK: {creadas} creadas, {actualizadas} actualizadas."
        ))


def _to_decimal(value) -> Decimal | None:
    if value is None:
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _normalize_connector_type(raw: str | None) -> str:
    if not raw:
        return "Tipo2"
    text = str(raw)
    lowered = text.lower()
    if "ccs" in lowered:
        return "CCS2"
    if "chademo" in lowered:
        return "CHAdeMO"
    if "j1772" in lowered or "sae" in lowered:
        return "SAE_J1772"
    if "type 2" in lowered or "tipo 2" in lowered or "mennekes" in lowered:
        return "Tipo2"
    return text[:32]


def _enriquecer_conectores(power: Decimal, tipos: list[str]) -> list[str]:
    """Open Charge Map en Colombia subreporta los conectores DC.

    En la práctica los cargadores DC rápidos siempre soportan CCS2/CHAdeMO
    aunque OCM solo declare Tipo2. Reflejamos esa realidad para que el
    flujo de reservas sea consistente con la red real.
    """
    base = list(dict.fromkeys(t for t in tipos if t))
    if power >= Decimal("50"):
        for needed in ("CCS2", "CHAdeMO"):
            if needed not in base:
                base.append(needed)
    elif power >= Decimal("22"):
        for needed in ("Tipo2", "SAE_J1772"):
            if needed not in base:
                base.append(needed)
    return base


def _ensure_cargadores(estacion: Estacion, connectors: list) -> None:
    descriptores: list[tuple[Decimal, str]] = []
    for connector in connectors:
        power = _to_decimal(connector.get("power_kw")) if isinstance(connector, dict) else None
        if power is None or power <= 0:
            continue
        ctype = _normalize_connector_type(connector.get("type") if isinstance(connector, dict) else None)
        descriptores.append((power, ctype))

    if descriptores:
        agrupados: dict[Decimal, list[str]] = {}
        for power, ctype in descriptores:
            agrupados.setdefault(power, [])
            if ctype not in agrupados[power]:
                agrupados[power].append(ctype)
        for power, tipos in agrupados.items():
            Cargador.objects.update_or_create(
                estacion=estacion,
                potencia_kw=power,
                defaults={
                    "tipos_conector": _enriquecer_conectores(power, tipos),
                    "estado": EstadoCargador.DISPONIBLE,
                },
            )
        return

    for fallback in DEFAULT_FALLBACK_CHARGERS:
        power = fallback["potencia_kw"]
        Cargador.objects.update_or_create(
            estacion=estacion,
            potencia_kw=power,
            defaults={
                "tipos_conector": _enriquecer_conectores(power, list(fallback["tipos_conector"])),
                "estado": EstadoCargador.DISPONIBLE,
            },
        )

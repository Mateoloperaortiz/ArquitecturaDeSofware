"""Utilidades de fechas."""

from datetime import datetime


def parse_iso_datetime(raw: str) -> datetime:
    normalized = raw.replace("Z", "+00:00")
    return datetime.fromisoformat(normalized)

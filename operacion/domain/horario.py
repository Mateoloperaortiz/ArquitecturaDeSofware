"""Logica de dominio para horarios de estaciones."""

from datetime import datetime

from django.utils import timezone


def estacion_esta_abierta(horario: str, activa: bool, fecha_hora: datetime) -> bool:
    """Determina si una estacion esta abierta en la fecha/hora dada."""
    if not activa:
        return False
    try:
        apertura_raw, cierre_raw = horario.split("-")
        apertura = datetime.strptime(apertura_raw.strip(), "%H:%M").time()
        cierre = datetime.strptime(cierre_raw.strip(), "%H:%M").time()
    except ValueError:
        return activa
    hora = timezone.localtime(fecha_hora).time()
    return apertura <= hora <= cierre

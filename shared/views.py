"""Vistas de interfaz para CargaYA."""

from django.shortcuts import render

from operacion.models import Estacion


def home(request):
    """Renderiza el panel web simple de operaciones."""
    estaciones = Estacion.objects.filter(activa=True).order_by("nombre")
    return render(request, "shared/index.html", {"estaciones": estaciones})

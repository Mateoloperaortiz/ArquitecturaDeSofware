"""Vistas de interfaz para CargaYA."""

from django.shortcuts import render


def home(request):
    """Renderiza el panel web simple de operaciones."""
    return render(request, "shared/index.html")

"""Inicializa Django para que los microservicios reutilicen el dominio del monorepo."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def bootstrap_django() -> None:
    root = Path(__file__).resolve().parents[2]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "cargaya.settings")

    from django.apps import apps

    if apps.ready:
        return

    import django

    django.setup()

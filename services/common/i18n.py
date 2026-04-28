"""Activacion de idioma en Flask usando el catálogo gettext de Django."""

from __future__ import annotations

from django.utils.translation import activate, deactivate


def resolve_language(header_value: str | None) -> str:
    if not header_value:
        return "es-co"
    normalized = header_value.lower()
    if normalized.startswith("en"):
        return "en"
    return "es-co"


def register_i18n_hooks(app) -> None:
    @app.before_request
    def _activate_language():
        from flask import request

        activate(resolve_language(request.headers.get("Accept-Language")))

    @app.teardown_request
    def _deactivate_language(_exc):
        deactivate()

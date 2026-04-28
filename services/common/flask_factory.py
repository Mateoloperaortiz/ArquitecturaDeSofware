"""Factory base para construir servicios Flask homogéneos."""

from __future__ import annotations

from flask import Flask, jsonify

from services.common.i18n import register_i18n_hooks


def create_service_app(name: str) -> Flask:
    app = Flask(name)
    register_i18n_hooks(app)

    @app.get("/health")
    def health():
        return jsonify({"service": name, "status": "ok"}), 200

    return app

"""Publicacion simple de eventos hacia Celery."""

from __future__ import annotations

import logging

from django.conf import settings

logger = logging.getLogger(__name__)


def publish_event(event_name: str, payload: dict) -> None:
    from shared.tasks import record_domain_event

    if settings.CELERY_TASK_ALWAYS_EAGER:
        record_domain_event(event_name, payload)
        return

    try:
        record_domain_event.delay(event_name, payload)
    except Exception:
        logger.warning(
            "No fue posible publicar el evento '%s'; el flujo principal continuara.",
            event_name,
            exc_info=True,
        )

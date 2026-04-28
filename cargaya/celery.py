"""Aplicacion Celery para tareas asincronas y programadas."""

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "cargaya.settings")

app = Celery("cargaya")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@app.task(bind=True)
def debug_task(self):
    print(f"Celery request: {self.request!r}")

"""Rutas principales de CargaYA."""

from django.contrib import admin
from django.urls import include, path
from django.views.i18n import set_language

from shared.views import diagnostico, health, home

urlpatterns = [
    path("", home, name="home"),
    path("diagnostico/", diagnostico, name="diagnostico"),
    path("health/", health, name="health"),
    path("i18n/setlang/", set_language, name="set_language"),
    path("admin/", admin.site.urls),
    path("api/v1/", include("api.urls")),
]

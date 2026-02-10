"""Rutas principales de CargaYA."""

from django.contrib import admin
from django.urls import include, path
from shared.views import home

urlpatterns = [
    path("", home, name="home"),
    path("admin/", admin.site.urls),
    path("api/v1/", include("api.urls")),
]

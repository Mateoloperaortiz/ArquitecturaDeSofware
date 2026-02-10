from django.contrib import admin

from .models import Cargador, Estacion, SesionCarga


@admin.register(Estacion)
class EstacionAdmin(admin.ModelAdmin):
    list_display = ("nombre", "operador", "ubicacion", "activa")


@admin.register(Cargador)
class CargadorAdmin(admin.ModelAdmin):
    list_display = ("id", "estacion", "potencia_kw", "estado")
    list_filter = ("estado", "estacion")


@admin.register(SesionCarga)
class SesionCargaAdmin(admin.ModelAdmin):
    list_display = ("id", "reserva", "estado", "kwh_consumidos", "inicio_real", "fin_carga_real")
    list_filter = ("estado",)

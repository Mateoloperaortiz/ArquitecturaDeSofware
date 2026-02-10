from django.contrib import admin

from .models import Cobro


@admin.register(Cobro)
class CobroAdmin(admin.ModelAdmin):
    list_display = ("id", "tipo", "monto", "estado", "referencia_tipo", "referencia_id")
    list_filter = ("estado", "tipo", "referencia_tipo")

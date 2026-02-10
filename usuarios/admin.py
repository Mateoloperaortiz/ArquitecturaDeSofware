from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario, Vehiculo


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        (
            "CargaYA",
            {"fields": ("estado_cuenta", "strikes_no_show")},
        ),
    )
    list_display = ("username", "email", "estado_cuenta", "strikes_no_show", "is_staff")


@admin.register(Vehiculo)
class VehiculoAdmin(admin.ModelAdmin):
    list_display = ("placa", "usuario", "tipo_conector", "capacidad_kwh")
    search_fields = ("placa", "usuario__username")

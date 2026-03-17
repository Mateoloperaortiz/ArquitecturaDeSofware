"""Rutas API v1 para CargaYA."""

from django.urls import path

from api.views import (
    CobroListView,
    CuentaView,
    DisponibilidadView,
    ReservaCancelarView,
    ReservaCheckInView,
    ReservaConfirmarView,
    ReservaCreateView,
    SesionFinalizarView,
    SesionIniciarView,
)

urlpatterns = [
    path("disponibilidad", DisponibilidadView.as_view(), name="disponibilidad"),
    path("reservas", ReservaCreateView.as_view(), name="reserva-crear"),
    path("reservas/<int:reserva_id>/confirmar", ReservaConfirmarView.as_view(), name="reserva-confirmar"),
    path("reservas/<int:reserva_id>/check-in", ReservaCheckInView.as_view(), name="reserva-check-in"),
    path("reservas/<int:reserva_id>/cancelar", ReservaCancelarView.as_view(), name="reserva-cancelar"),
    path("sesiones/iniciar", SesionIniciarView.as_view(), name="sesion-iniciar"),
    path("sesiones/<int:sesion_id>/finalizar", SesionFinalizarView.as_view(), name="sesion-finalizar"),
    path("cobros", CobroListView.as_view(), name="cobro-listar"),
    path("cuenta", CuentaView.as_view(), name="cuenta"),
]

"""Rutas API v1 para CargaYA."""

from django.urls import path

from api.views import (
    CobroListView,
    CuentaView,
    DisponibilidadView,
    EstacionesView,
    IntegracionAliadoView,
    LoginView,
    MetodoPagoDetailView,
    MetodosPagoListView,
    OpenChargeMapView,
    RegistroView,
    ReservaCancelarView,
    ReservaCheckInView,
    ReservaConfirmarView,
    ReservaCreateView,
    SesionFinalizarView,
    SesionIniciarView,
    SystemInfoView,
    VehiculoDetailView,
    VehiculosListView,
)

urlpatterns = [
    path("disponibilidad", DisponibilidadView.as_view(), name="disponibilidad"),
    path("estaciones", EstacionesView.as_view(), name="estaciones-list"),
    path("reservas", ReservaCreateView.as_view(), name="reserva-crear"),
    path("reservas/<int:reserva_id>/confirmar", ReservaConfirmarView.as_view(), name="reserva-confirmar"),
    path("reservas/<int:reserva_id>/check-in", ReservaCheckInView.as_view(), name="reserva-check-in"),
    path("reservas/<int:reserva_id>/cancelar", ReservaCancelarView.as_view(), name="reserva-cancelar"),
    path("sesiones/iniciar", SesionIniciarView.as_view(), name="sesion-iniciar"),
    path("sesiones/<int:sesion_id>/finalizar", SesionFinalizarView.as_view(), name="sesion-finalizar"),
    path("cobros", CobroListView.as_view(), name="cobro-listar"),
    path("cuenta", CuentaView.as_view(), name="cuenta"),
    path("auth/registro", RegistroView.as_view(), name="auth-registro"),
    path("auth/login", LoginView.as_view(), name="auth-login"),
    path("usuarios/me", CuentaView.as_view(), name="usuario-me"),
    path("usuarios/me/vehiculos", VehiculosListView.as_view(), name="vehiculos-list"),
    path("usuarios/me/vehiculos/<int:vehiculo_id>", VehiculoDetailView.as_view(), name="vehiculo-detail"),
    path("usuarios/me/metodos-pago", MetodosPagoListView.as_view(), name="metodos-pago-list"),
    path("usuarios/me/metodos-pago/<int:metodo_id>", MetodoPagoDetailView.as_view(), name="metodo-pago-detail"),
    path("system-info", SystemInfoView.as_view(), name="system-info"),
    path("integraciones/aliado", IntegracionAliadoView.as_view(), name="integracion-aliado"),
    path("integraciones/open-charge-map", OpenChargeMapView.as_view(), name="integracion-open-charge-map"),
]

"""Vistas de interfaz para CargaYA."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import JsonResponse
from django.shortcuts import render
from django.utils.translation import gettext as _


def _home_messages():
    return {
        "dash": _("—"),
        "httpError": _("Error HTTP {status}"),
        "missingFieldRoute": _('Falta el campo "{field}" para construir la ruta.'),
        "processing": _("Procesando…"),
        "searchingChargers": _("Buscando cargadores…"),
        "selectButton": _("Seleccionar"),
        "validationRequired": _("Completa este campo."),
        "validationNumber": _("Ingresa un número válido."),
        "validationDateTime": _("Ingresa fecha y hora válidas."),
        "validationDateRange": _("La fecha de salida debe ser posterior a la llegada."),
        "estadoPendiente": _("Pendiente de confirmación"),
        "estadoConfirmada": _("Confirmada"),
        "estadoCheckedIn": _("Llegada registrada"),
        "estadoCancelada": _("Cancelada"),
        "estadoExpirada": _("Expirada"),
        "estadoActiva": _("Activa"),
        "estadoFinalizada": _("Finalizada"),
        "speedUltra": _("Ultra Rápido"),
        "speedFast": _("Rápido"),
        "speedMid": _("Semi-rápido"),
        "speedStandard": _("Estándar"),
        "stationFallback": _("Estación"),
        "noChargersTitle": _("No encontramos cargadores disponibles en ese horario."),
        "noChargersHint": _("Intenta con otro rango de tiempo."),
        "chargerAvailable": _("{count} cargador disponible"),
        "chargersAvailable": _("{count} cargadores disponibles"),
        "estimateLabel": _("Tarifa: %(tarifa)s COP/kWh | Idle: %(idle)s COP/min (%(gracia)s min gratis)")
        % {
            "tarifa": settings.TARIFA_KWH,
            "idle": settings.TARIFA_IDLE_POR_MINUTO,
            "gracia": settings.IDLE_TOLERANCIA_MINUTOS,
        },
        "reservationCreated": _("Reserva creada"),
        "referenceLabel": _("Referencia"),
        "fieldStatus": _("Estado"),
        "fieldArrival": _("Llegada"),
        "fieldDeparture": _("Salida"),
        "fieldCharger": _("Cargador"),
        "fieldCheckinToken": _("Token de check-in"),
        "sessionRunning": _("Sesión en curso"),
        "sessionChargingTime": _("Tiempo cargando"),
        "billingFinished": _("Sesión finalizada"),
        "billingSummary": _("Resumen de cobros"),
        "billingTotal": _("Total"),
        "billingEmpty": _("Sin cobros registrados."),
        "fieldCharge": _("Cobro"),
        "accountStrikes": _("{count} strikes"),
        "sessionResumed": _("Sesión retomada"),
        "reservationRestored": _("Reserva activa restaurada"),
        "historyLoadError": _("Error al cargar el historial."),
        "accountNotFound": _("Usuario no encontrado"),
        "reservationCreatedToast": _("Reserva creada exitosamente"),
        "reservationCreateError": _("No se pudo crear la reserva."),
        "reservationConfirmedToast": _("Reserva confirmada"),
        "reservationConfirmError": _("No se pudo confirmar la reserva."),
        "reservationConfirmToastError": _("Error al confirmar"),
        "reservationCancelledToast": _("Reserva cancelada"),
        "reservationCancelError": _("No se pudo cancelar la reserva."),
        "sessionStartedToast": _("Sesión de carga iniciada"),
        "sessionStartError": _("No se pudo iniciar la sesión."),
        "sessionFinishedToast": _("Sesión finalizada"),
        "sessionFinishError": _("No se pudo finalizar la sesión."),
        "checkinToast": _("Check-in exitoso"),
        "checkinError": _("No se pudo registrar el check-in."),
        "checkinToastError": _("Error en check-in"),
        "reservationConfirmedFeedback": _("Reserva confirmada. Dirígete al punto de carga."),
        "checkinFeedback": _("Check-in registrado. Ya puedes conectar el cable."),
        "confirmCancel": _("¿Seguro que quieres cancelar esta reserva?"),
        "readyToCharge": _("Listo para cargar"),
        "startingSession": _("Iniciando sesión…"),
        "charging": _("¡Cargando!"),
        "newSessionReady": _("¡Listo para una nueva carga!"),
        "chargerLoadError": _("No se pudieron cargar los cargadores."),
        "stationAny": _("Cualquier estación"),
        "connectorAny": _("Cualquier tipo"),
        "loadingStations": _("Cargando estaciones…"),
        "heroTitle": _("Encuentra tu próxima carga"),
        "heroSubtitle": _("Estaciones reales cerca de ti, reserva en segundos y paga sin sorpresas."),
        "stationLabelOcm": _("Estación real"),
        "stationLabelCargaya": _("Red CargaYA"),
        "chargerIncompatible": _("Tu vehículo no es compatible con este cargador"),
        "activeVehicleRequired": _("No hay un vehículo activo para crear la reserva."),
    }


def _diagnostico_messages():
    return {
        "dash": _("—"),
        "httpError": _("Error HTTP {status}"),
        "systemInfoUnavailable": _("No fue posible cargar el estado del sistema."),
        "allyTeamFallback": _("Equipo aliado"),
        "allyUnavailable": _("La integración aliada no está disponible en este momento."),
        "statusAvailable": _("Disponible"),
        "statusDegraded": _("Degradado"),
        "statusOk": _("Correcto"),
        "statusEmpty": _("Sin datos"),
        "openChargeMapName": _("Open Charge Map"),
        "ocmStationsAdapted": _("{count} estaciones adaptadas"),
        "ocmUnavailable": _("No fue posible consultar Open Charge Map."),
    }


def _serialize_active_vehicle(user):
    vehiculos = getattr(user, "vehiculos", None)
    if vehiculos is None:
        return None
    vehiculo = vehiculos.order_by("id").first()
    if vehiculo is None:
        return None
    return {
        "id": vehiculo.id,
        "placa": vehiculo.placa,
        "tipo_conector": vehiculo.tipo_conector,
        "capacidad_kwh": str(vehiculo.capacidad_kwh),
    }


def _active_account_config(request):
    User = get_user_model()
    user = getattr(request, "user", None)
    if not getattr(user, "is_authenticated", False):
        user = None

    if user is None:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            try:
                from services.usuarios_service.auth import decode_token

                claims = decode_token(auth_header.removeprefix("Bearer "))
                user = User.objects.filter(pk=claims.get("user_id")).first()
            except Exception:
                user = None

    if user is None:
        user = User.objects.filter(is_superuser=False).order_by("id").first() or User.objects.filter(pk=1).first()

    if user is None:
        return {"id": None, "username": "", "vehiculo_activo": None}

    return {
        "id": user.id,
        "username": user.username,
        "vehiculo_activo": _serialize_active_vehicle(user),
    }


def home(request):
    """Renderiza el shell web que consume microservicios."""
    current_language = getattr(request, "LANGUAGE_CODE", settings.LANGUAGE_CODE)
    frontend_config = {
        "language": current_language,
        "account": _active_account_config(request),
        "endpoints": {
            "cuenta": "/api/v1/cuenta",
            "cobros": "/api/v1/cobros",
            "disponibilidad": "/api/v1/disponibilidad",
            "reservas": "/api/v1/reservas",
            "sesionesIniciar": "/api/v1/sesiones/iniciar",
            "sesionesBase": "/api/v1/sesiones",
            "estaciones": "/api/v1/estaciones",
            "vehiculos": "/api/v1/usuarios/me/vehiculos",
        },
        "tariffs": {
            "kwh": str(settings.TARIFA_KWH),
            "idlePerMinute": str(settings.TARIFA_IDLE_POR_MINUTO),
            "idleGraceMinutes": settings.IDLE_TOLERANCIA_MINUTOS,
        },
        "map": {
            "lat": settings.MAP_DEFAULT_LAT,
            "lng": settings.MAP_DEFAULT_LNG,
            "zoom": settings.MAP_DEFAULT_ZOOM,
        },
        "messages": _home_messages(),
    }
    return render(
        request,
        "shared/index.html",
        {
            "languages": settings.LANGUAGES,
            "current_language": current_language,
            "map_default_lat": settings.MAP_DEFAULT_LAT,
            "map_default_lng": settings.MAP_DEFAULT_LNG,
            "map_default_zoom": settings.MAP_DEFAULT_ZOOM,
            "service_proxy_enabled": settings.SERVICE_PROXY_ENABLED,
            "frontend_config": frontend_config,
        },
    )


def diagnostico(request):
    """Panel interno con el estado real de los microservicios y adapters."""
    current_language = getattr(request, "LANGUAGE_CODE", settings.LANGUAGE_CODE)
    frontend_config = {
        "language": current_language,
        "endpoints": {
            "systemInfo": "/api/v1/system-info",
            "ally": "/api/v1/integraciones/aliado",
            "openChargeMap": "/api/v1/integraciones/open-charge-map",
        },
        "messages": _diagnostico_messages(),
    }
    return render(
        request,
        "shared/diagnostico.html",
        {
            "languages": settings.LANGUAGES,
            "current_language": current_language,
            "frontend_config": frontend_config,
        },
    )


def health(_request):
    return JsonResponse(
        {
            "service": "web-bff",
            "status": "ok",
            "environment": settings.APP_ENV,
            "version": settings.APP_VERSION,
        }
    )

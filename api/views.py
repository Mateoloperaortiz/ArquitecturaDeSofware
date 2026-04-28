"""Vistas DRF delgadas para CargaYA."""

from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from services.common.contracts import error_payload
from services.common.http_client import ServiceHttpError
from services.integraciones_service.handlers import handle_ally, handle_open_charge_map, handle_system_info
from services.operacion_service.handlers import handle_estaciones_list, handle_sesion_finalizar, handle_sesion_iniciar
from services.pagos_service.handlers import handle_cobro_list
from services.reservas_service.handlers import (
    handle_disponibilidad,
    handle_reserva_cancelar,
    handle_reserva_check_in,
    handle_reserva_confirmar,
    handle_reserva_create,
)
from shared.service_gateway import forward_request


def _service_response(payload, http_status: int) -> Response:
    return Response(payload, status=http_status)


def _accept_language(request) -> str:
    return request.headers.get("Accept-Language") or getattr(request, "LANGUAGE_CODE", "es-co")


def _dispatch(request, service_name: str, path: str, method: str, local_handler, *handler_args, **handler_kwargs) -> Response:
    if settings.SERVICE_PROXY_ENABLED:
        try:
            payload, http_status = forward_request(
                service_name,
                path,
                method,
                query_params=request.query_params.dict() if method == "GET" else None,
                json_body=request.data if method != "GET" else None,
                accept_language=_accept_language(request),
            )
        except ServiceHttpError as exc:
            return _service_response(exc.payload, exc.status_code)
        except Exception:
            return _service_response(
                error_payload("service_unavailable", "No fue posible contactar el microservicio"),
                status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return _service_response(payload, http_status)

    payload, http_status = local_handler(*handler_args, **handler_kwargs)
    return _service_response(payload, http_status)


class DisponibilidadView(APIView):
    def get(self, request):
        return _dispatch(
            request,
            "reservas",
            "/api/v1/disponibilidad",
            "GET",
            handle_disponibilidad,
            request.query_params.dict(),
        )


class ReservaCreateView(APIView):
    def post(self, request):
        return _dispatch(
            request,
            "reservas",
            "/api/v1/reservas",
            "POST",
            handle_reserva_create,
            request.data,
        )


class ReservaConfirmarView(APIView):
    def post(self, request, reserva_id: int):
        return _dispatch(
            request,
            "reservas",
            f"/api/v1/reservas/{reserva_id}/confirmar",
            "POST",
            handle_reserva_confirmar,
            reserva_id,
        )


class ReservaCheckInView(APIView):
    def post(self, request, reserva_id: int):
        return _dispatch(
            request,
            "reservas",
            f"/api/v1/reservas/{reserva_id}/check-in",
            "POST",
            handle_reserva_check_in,
            reserva_id,
            request.data,
        )


class ReservaCancelarView(APIView):
    def post(self, request, reserva_id: int):
        return _dispatch(
            request,
            "reservas",
            f"/api/v1/reservas/{reserva_id}/cancelar",
            "POST",
            handle_reserva_cancelar,
            reserva_id,
        )


class EstacionesView(APIView):
    def get(self, request):
        return _dispatch(
            request,
            "operacion",
            "/api/v1/estaciones",
            "GET",
            handle_estaciones_list,
        )


class SesionIniciarView(APIView):
    def post(self, request):
        return _dispatch(
            request,
            "operacion",
            "/api/v1/sesiones/iniciar",
            "POST",
            handle_sesion_iniciar,
            request.data,
        )


class SesionFinalizarView(APIView):
    def post(self, request, sesion_id: int):
        return _dispatch(
            request,
            "operacion",
            f"/api/v1/sesiones/{sesion_id}/finalizar",
            "POST",
            handle_sesion_finalizar,
            sesion_id,
            request.data,
        )


class CobroListView(APIView):
    def get(self, request):
        return _dispatch(
            request,
            "pagos",
            "/api/v1/cobros",
            "GET",
            handle_cobro_list,
            request.query_params.dict(),
        )


class SystemInfoView(APIView):
    def get(self, request):
        return _dispatch(
            request,
            "integraciones",
            "/api/v1/system-info",
            "GET",
            handle_system_info,
        )


class IntegracionAliadoView(APIView):
    def get(self, request):
        return _dispatch(
            request,
            "integraciones",
            "/api/v1/integraciones/aliado",
            "GET",
            handle_ally,
        )


class OpenChargeMapView(APIView):
    def get(self, request):
        return _dispatch(
            request,
            "integraciones",
            "/api/v1/integraciones/open-charge-map",
            "GET",
            handle_open_charge_map,
            request.query_params.dict(),
        )


class CuentaView(APIView):
    def get(self, request):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user = User.objects.filter(pk=1).first()
        if not user:
            return Response(error_payload("not_found", "Usuario no encontrado"), status=404)
        return Response({
            "id": user.id,
            "username": user.username,
            "estado_cuenta": getattr(user, "estado_cuenta", "ACTIVA"),
            "strikes_no_show": getattr(user, "strikes_no_show", 0),
        })

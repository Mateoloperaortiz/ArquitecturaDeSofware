"""Vistas DRF delgadas para CargaYA."""

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from api.dependencies import get_cobro_service, get_reserva_service, get_sesion_service
from api.serializers import (
    CheckInSerializer,
    CobroListQuerySerializer,
    CobroSerializer,
    DisponibilidadQuerySerializer,
    FinalizarSesionSerializer,
    IniciarSesionSerializer,
    ReservaCreateSerializer,
    ReservaSerializer,
)
from shared.domain.exceptions import ConflictError, DomainError, NotFoundError


def _error_response(exc: DomainError) -> Response:
    if isinstance(exc, NotFoundError):
        code = status.HTTP_404_NOT_FOUND
    elif isinstance(exc, ConflictError):
        code = status.HTTP_409_CONFLICT
    else:
        code = status.HTTP_400_BAD_REQUEST
    return Response({"error": str(exc)}, status=code)


class DisponibilidadView(APIView):
    def get(self, request):
        serializer = DisponibilidadQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            cargadores = get_reserva_service().disponibilidad(**data)
        except DomainError as exc:
            return _error_response(exc)
        payload = [
            {
                "id": c.id,
                "estacion_id": c.estacion_id,
                "estacion_nombre": c.estacion.nombre,
                "potencia_kw": str(c.potencia_kw),
                "tipos_conector": c.tipos_conector,
                "estado": c.estado,
            }
            for c in cargadores
        ]
        return Response(payload)


class ReservaCreateView(APIView):
    def post(self, request):
        serializer = ReservaCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            reserva = get_reserva_service().crear_reserva(**serializer.validated_data)
        except DomainError as exc:
            return _error_response(exc)
        return Response(ReservaSerializer(reserva).data, status=status.HTTP_201_CREATED)


class ReservaConfirmarView(APIView):
    def post(self, request, reserva_id: int):
        try:
            reserva = get_reserva_service().confirmar_reserva(reserva_id)
        except DomainError as exc:
            return _error_response(exc)
        return Response(ReservaSerializer(reserva).data)


class ReservaCheckInView(APIView):
    def post(self, request, reserva_id: int):
        serializer = CheckInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            reserva = get_reserva_service().registrar_check_in(reserva_id, serializer.validated_data["token_check_in"])
        except DomainError as exc:
            return _error_response(exc)
        return Response(ReservaSerializer(reserva).data)


class ReservaCancelarView(APIView):
    def post(self, request, reserva_id: int):
        try:
            reserva = get_reserva_service().cancelar_reserva(reserva_id)
        except DomainError as exc:
            return _error_response(exc)
        return Response(ReservaSerializer(reserva).data)


class SesionIniciarView(APIView):
    def post(self, request):
        serializer = IniciarSesionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            sesion = get_sesion_service().iniciar_sesion(serializer.validated_data["reserva_id"])
        except DomainError as exc:
            return _error_response(exc)
        return Response({"id": sesion.id, "reserva_id": sesion.reserva_id, "estado": sesion.estado}, status=status.HTTP_201_CREATED)


class SesionFinalizarView(APIView):
    def post(self, request, sesion_id: int):
        serializer = FinalizarSesionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            sesion, cobros = get_sesion_service().finalizar_sesion(sesion_id, **serializer.validated_data)
        except DomainError as exc:
            return _error_response(exc)
        return Response({"sesion_id": sesion.id, "estado": sesion.estado, "cobros": CobroSerializer(cobros, many=True).data})


class CobroListView(APIView):
    def get(self, request):
        serializer = CobroListQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        cobros = get_cobro_service().listar_cobros(**serializer.validated_data)
        return Response(CobroSerializer(cobros, many=True).data)


class CuentaView(APIView):
    def get(self, request):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user = User.objects.filter(pk=1).first()
        if not user:
            return Response({"error": "Usuario no encontrado"}, status=404)
        return Response({
            "id": user.id,
            "username": user.username,
            "estado_cuenta": getattr(user, "estado_cuenta", "ACTIVA"),
            "strikes_no_show": getattr(user, "strikes_no_show", 0),
        })

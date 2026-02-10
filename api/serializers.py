"""Serializers DRF para CargaYA."""

from rest_framework import serializers

from pagos.models import Cobro
from reservas.models import Reserva


class DisponibilidadQuerySerializer(serializers.Serializer):
    inicio = serializers.DateTimeField()
    fin = serializers.DateTimeField()
    estacion_id = serializers.IntegerField(required=False)
    tipo_conector = serializers.CharField(required=False)


class ReservaCreateSerializer(serializers.Serializer):
    usuario_id = serializers.IntegerField()
    vehiculo_id = serializers.IntegerField()
    cargador_id = serializers.IntegerField()
    ventana_inicio = serializers.DateTimeField()
    ventana_fin = serializers.DateTimeField()
    gracia_minutos = serializers.IntegerField(required=False, min_value=1)


class ReservaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reserva
        fields = [
            "id",
            "usuario_id",
            "vehiculo_id",
            "cargador_id",
            "ventana_inicio",
            "ventana_fin",
            "gracia_minutos",
            "estado",
            "token_check_in",
        ]


class CheckInSerializer(serializers.Serializer):
    token_check_in = serializers.CharField()


class IniciarSesionSerializer(serializers.Serializer):
    reserva_id = serializers.IntegerField()


class FinalizarSesionSerializer(serializers.Serializer):
    kwh_consumidos = serializers.DecimalField(max_digits=8, decimal_places=2)
    liberado_en = serializers.DateTimeField(required=False)


class CobroSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cobro
        fields = [
            "id",
            "referencia_tipo",
            "referencia_id",
            "tipo",
            "monto",
            "estado",
            "transaccion_id",
        ]


class CobroListQuerySerializer(serializers.Serializer):
    referencia_tipo = serializers.CharField(required=False)
    referencia_id = serializers.IntegerField(required=False)

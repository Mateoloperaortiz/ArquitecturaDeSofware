"""Serializers DRF para usuarios_service."""

from __future__ import annotations

from django.utils.translation import gettext as _
from rest_framework import serializers

from usuarios.models import MetodoPago, Usuario, Vehiculo


class RegistroSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = Usuario
        fields = ["username", "email", "password", "first_name", "last_name"]
        extra_kwargs = {
            "email": {"required": True, "allow_blank": False},
            "first_name": {"required": False, "allow_blank": True},
            "last_name": {"required": False, "allow_blank": True},
        }

    def validate_username(self, value: str) -> str:
        if Usuario.objects.filter(username=value).exists():
            raise serializers.ValidationError(_("El nombre de usuario ya existe."))
        return value

    def validate_email(self, value: str) -> str:
        if value and Usuario.objects.filter(email=value).exists():
            raise serializers.ValidationError(_("El correo ya está registrado."))
        return value

    def create(self, validated_data: dict) -> Usuario:
        password = validated_data.pop("password")
        user = Usuario(**validated_data)
        user.set_password(password)
        user.save()
        return user


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class UsuarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Usuario
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "estado_cuenta",
            "strikes_no_show",
        ]
        read_only_fields = ["id", "estado_cuenta", "strikes_no_show"]


class VehiculoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehiculo
        fields = ["id", "placa", "tipo_conector", "capacidad_kwh"]


class MetodoPagoSerializer(serializers.ModelSerializer):
    class Meta:
        model = MetodoPago
        fields = ["id", "tipo", "alias", "last4", "es_principal", "creado_en"]
        read_only_fields = ["id", "creado_en"]

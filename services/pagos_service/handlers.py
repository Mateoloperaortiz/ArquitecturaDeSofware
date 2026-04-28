"""Handlers de pagos compartidos entre Flask y Django."""

from __future__ import annotations

from decimal import Decimal

from django.utils.translation import gettext as _

from api.dependencies import get_cobro_service
from api.serializers import CobroListQuerySerializer, CobroSerializer
from services.common.contracts import serializer_error, success


class InternalCobroSerializer(CobroListQuerySerializer):
    pass


def handle_cobro_list(query_params: dict):
    serializer = CobroListQuerySerializer(data=query_params)
    if not serializer.is_valid():
        return serializer_error(serializer.errors)
    cobros = get_cobro_service().listar_cobros(**serializer.validated_data)
    return success(CobroSerializer(cobros, many=True).data)


def handle_internal_cobro_create(payload: dict):
    required = ["referencia_tipo", "referencia_id", "tipo", "monto"]
    missing = [field for field in required if payload.get(field) in {None, ""}]
    if missing:
        return serializer_error({field: [_("Este campo es obligatorio.")] for field in missing})
    cobro = get_cobro_service().generar_cobro(
        referencia_tipo=payload["referencia_tipo"],
        referencia_id=int(payload["referencia_id"]),
        tipo=payload["tipo"],
        monto=Decimal(str(payload["monto"])),
        capturar=bool(payload.get("capturar", False)),
    )
    return success(CobroSerializer(cobro).data, 201)

"""Comando para crear datos demo reproducibles."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from operacion.models import Cargador, Estacion
from shared.domain.enums import EstadoCargador, EstadoCuenta
from usuarios.models import Vehiculo

DEMO_USERNAME = "demo_cargaya"
DEMO_PASSWORD = "DemoCargaYA123!"
DEMO_EMAIL = "demo.cargaya@example.com"
DEMO_PLACA = "DEMO2026"
DEMO_TIPO_CONECTOR = "CCS2"
DEMO_CAPACIDAD_KWH = Decimal("64.00")
DEMO_ESTACION_NOMBRE = "Estacion Demo CargaYA"
DEMO_ESTACION_UBICACION = "Medellin"
DEMO_ESTACION_OPERADOR = "CargaYA"
DEMO_ESTACION_HORARIO = "00:00-23:59"
DEMO_CARGADOR_POTENCIA = Decimal("80.00")
DEMO_CARGADOR_CONECTORES = ["CCS2", "Tipo2"]


class Command(BaseCommand):
    help = "Crea o actualiza datos base para demo funcional del panel web"

    def handle(self, *args, **options):
        usuario = self._seed_usuario()
        vehiculo = self._seed_vehiculo(usuario)
        estacion = self._seed_estacion()
        cargador = self._seed_cargador(estacion)

        self.stdout.write(self.style.SUCCESS("Datos demo listos."))
        self.stdout.write(f"usuario_id={usuario.id} username={usuario.username} password={DEMO_PASSWORD}")
        self.stdout.write(f"vehiculo_id={vehiculo.id} placa={vehiculo.placa}")
        self.stdout.write(f"estacion_id={estacion.id} nombre={estacion.nombre}")
        self.stdout.write(f"cargador_id={cargador.id} conectores={','.join(cargador.tipos_conector)}")

    def _seed_usuario(self):
        user_model = get_user_model()
        usuario, _ = user_model.objects.get_or_create(
            username=DEMO_USERNAME,
            defaults={
                "email": DEMO_EMAIL,
                "first_name": "Demo",
                "last_name": "CargaYA",
            },
        )
        usuario.email = DEMO_EMAIL
        usuario.first_name = "Demo"
        usuario.last_name = "CargaYA"
        if hasattr(usuario, "estado_cuenta"):
            usuario.estado_cuenta = EstadoCuenta.ACTIVA
        if hasattr(usuario, "strikes_no_show"):
            usuario.strikes_no_show = 0
        usuario.set_password(DEMO_PASSWORD)
        usuario.save()
        return usuario

    def _seed_vehiculo(self, usuario):
        vehiculo, _ = Vehiculo.objects.get_or_create(
            placa=DEMO_PLACA,
            defaults={
                "usuario": usuario,
                "tipo_conector": DEMO_TIPO_CONECTOR,
                "capacidad_kwh": DEMO_CAPACIDAD_KWH,
            },
        )
        vehiculo.usuario = usuario
        vehiculo.tipo_conector = DEMO_TIPO_CONECTOR
        vehiculo.capacidad_kwh = DEMO_CAPACIDAD_KWH
        vehiculo.save()
        return vehiculo

    def _seed_estacion(self):
        estacion = (
            Estacion.objects.filter(
                nombre=DEMO_ESTACION_NOMBRE,
                ubicacion=DEMO_ESTACION_UBICACION,
                operador=DEMO_ESTACION_OPERADOR,
            )
            .order_by("id")
            .first()
        )
        if estacion is None:
            estacion = Estacion.objects.create(
                nombre=DEMO_ESTACION_NOMBRE,
                ubicacion=DEMO_ESTACION_UBICACION,
                horario=DEMO_ESTACION_HORARIO,
                operador=DEMO_ESTACION_OPERADOR,
                activa=True,
            )
            return estacion
        estacion.horario = DEMO_ESTACION_HORARIO
        estacion.activa = True
        estacion.save(update_fields=["horario", "activa"])
        return estacion

    def _seed_cargador(self, estacion: Estacion):
        cargador = (
            Cargador.objects.filter(
                estacion=estacion,
                potencia_kw=DEMO_CARGADOR_POTENCIA,
            )
            .order_by("id")
            .first()
        )
        if cargador is None:
            return Cargador.objects.create(
                estacion=estacion,
                potencia_kw=DEMO_CARGADOR_POTENCIA,
                tipos_conector=DEMO_CARGADOR_CONECTORES,
                estado=EstadoCargador.DISPONIBLE,
            )
        cargador.tipos_conector = DEMO_CARGADOR_CONECTORES
        cargador.estado = EstadoCargador.DISPONIBLE
        cargador.save(update_fields=["tipos_conector", "estado"])
        return cargador

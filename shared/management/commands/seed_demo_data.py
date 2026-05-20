"""Comando para crear datos demo reproducibles."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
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

# Estaciones en barrios de Medellín y área metropolitana
MEDELLIN_STATIONS = [
    {
        "nombre": "CargaYA El Tesoro",
        "ubicacion": "El Poblado, Medellín — C.C. El Tesoro",
        "horario": "07:00-22:00",
        "operador": "CargaYA",
        "latitud": Decimal("6.196684"),
        "longitud": Decimal("-75.558830"),
        "cargadores": [
            {"potencia_kw": Decimal("150.00"), "tipos_conector": ["CCS2", "CHAdeMO"]},
            {"potencia_kw": Decimal("50.00"),  "tipos_conector": ["CCS2", "CHAdeMO", "Tipo2"]},
            {"potencia_kw": Decimal("22.00"),  "tipos_conector": ["Tipo2", "SAE_J1772"]},
        ],
    },
    {
        "nombre": "CargaYA Laureles",
        "ubicacion": "Laureles, Medellín — Estadio Atanasio Girardot",
        "horario": "00:00-23:59",
        "operador": "CargaYA",
        "latitud": Decimal("6.255157"),
        "longitud": Decimal("-75.589218"),
        "cargadores": [
            {"potencia_kw": Decimal("80.00"), "tipos_conector": ["CCS2", "CHAdeMO"]},
            {"potencia_kw": Decimal("22.00"), "tipos_conector": ["Tipo2", "SAE_J1772"]},
        ],
    },
    {
        "nombre": "CargaYA Envigado",
        "ubicacion": "Envigado — Mayorca Mega Plaza",
        "horario": "09:00-21:00",
        "operador": "CargaYA",
        "latitud": Decimal("6.169928"),
        "longitud": Decimal("-75.590232"),
        "cargadores": [
            {"potencia_kw": Decimal("150.00"), "tipos_conector": ["CCS2"]},
            {"potencia_kw": Decimal("80.00"),  "tipos_conector": ["CCS2", "CHAdeMO"]},
            {"potencia_kw": Decimal("50.00"),  "tipos_conector": ["Tipo2", "SAE_J1772"]},
            {"potencia_kw": Decimal("22.00"),  "tipos_conector": ["Tipo2"]},
        ],
    },
    {
        "nombre": "CargaYA Belén",
        "ubicacion": "Belén, Medellín — C.C. La Frontera",
        "horario": "08:00-21:00",
        "operador": "CargaYA",
        "latitud": Decimal("6.206171"),
        "longitud": Decimal("-75.597015"),
        "cargadores": [
            {"potencia_kw": Decimal("80.00"), "tipos_conector": ["CCS2", "CHAdeMO"]},
            {"potencia_kw": Decimal("50.00"), "tipos_conector": ["CCS2"]},
            {"potencia_kw": Decimal("22.00"), "tipos_conector": ["Tipo2", "SAE_J1772"]},
        ],
    },
    {
        "nombre": "CargaYA Robledo",
        "ubicacion": "Robledo, Medellín — Universidad Nacional",
        "horario": "06:00-22:00",
        "operador": "CargaYA",
        "latitud": Decimal("6.275090"),
        "longitud": Decimal("-75.588202"),
        "cargadores": [
            {"potencia_kw": Decimal("80.00"), "tipos_conector": ["CCS2", "CHAdeMO"]},
            {"potencia_kw": Decimal("22.00"), "tipos_conector": ["Tipo2"]},
        ],
    },
    {
        "nombre": "CargaYA Sabaneta",
        "ubicacion": "Sabaneta — Parque Principal",
        "horario": "07:00-22:00",
        "operador": "CargaYA",
        "latitud": Decimal("6.150995"),
        "longitud": Decimal("-75.616132"),
        "cargadores": [
            {"potencia_kw": Decimal("150.00"), "tipos_conector": ["CCS2", "CHAdeMO"]},
            {"potencia_kw": Decimal("80.00"),  "tipos_conector": ["CCS2"]},
            {"potencia_kw": Decimal("50.00"),  "tipos_conector": ["Tipo2", "SAE_J1772"]},
        ],
    },
    {
        "nombre": "CargaYA Centro",
        "ubicacion": "El Centro, Medellín — Plaza Botero",
        "horario": "06:00-22:00",
        "operador": "CargaYA",
        "latitud": Decimal("6.251840"),
        "longitud": Decimal("-75.568850"),
        "cargadores": [
            {"potencia_kw": Decimal("50.00"), "tipos_conector": ["CCS2", "CHAdeMO"]},
            {"potencia_kw": Decimal("22.00"), "tipos_conector": ["Tipo2", "SAE_J1772"]},
        ],
    },
    {
        "nombre": "CargaYA Floresta",
        "ubicacion": "La América, Medellín — Metro Floresta",
        "horario": "00:00-23:59",
        "operador": "CargaYA",
        "latitud": Decimal("6.261143"),
        "longitud": Decimal("-75.599977"),
        "cargadores": [
            {"potencia_kw": Decimal("80.00"), "tipos_conector": ["CCS2", "CHAdeMO"]},
            {"potencia_kw": Decimal("22.00"), "tipos_conector": ["Tipo2"]},
        ],
    },
    {
        "nombre": "CargaYA Itagüí",
        "ubicacion": "Itagüí — C.C. San Nicolás",
        "horario": "08:00-21:00",
        "operador": "CargaYA",
        "latitud": Decimal("6.171901"),
        "longitud": Decimal("-75.611498"),
        "cargadores": [
            {"potencia_kw": Decimal("150.00"), "tipos_conector": ["CCS2"]},
            {"potencia_kw": Decimal("50.00"),  "tipos_conector": ["CCS2", "CHAdeMO"]},
            {"potencia_kw": Decimal("22.00"),  "tipos_conector": ["Tipo2", "SAE_J1772"]},
        ],
    },
    {
        "nombre": "CargaYA Bello",
        "ubicacion": "Bello — Puerta del Norte",
        "horario": "07:00-22:00",
        "operador": "CargaYA",
        "latitud": Decimal("6.336151"),
        "longitud": Decimal("-75.553801"),
        "cargadores": [
            {"potencia_kw": Decimal("80.00"), "tipos_conector": ["CCS2", "CHAdeMO"]},
            {"potencia_kw": Decimal("22.00"), "tipos_conector": ["Tipo2", "SAE_J1772"]},
        ],
    },
]


class Command(BaseCommand):
    help = "Crea o actualiza datos base para demo funcional del panel web"

    def handle(self, *args, **options):
        usuario = self._seed_usuario()
        vehiculo = self._seed_vehiculo(usuario)
        self._seed_medellin_stations()
        self._sync_open_charge_map()

        self.stdout.write(self.style.SUCCESS("Datos demo listos."))
        self.stdout.write(f"usuario_id={usuario.id}  username={usuario.username}  password={DEMO_PASSWORD}")
        self.stdout.write(f"vehiculo_id={vehiculo.id}  placa={vehiculo.placa}")
        self.stdout.write(f"Estaciones Medellín: {Estacion.objects.filter(operador='CargaYA').count()}")
        self.stdout.write(f"Estaciones OCM: {Estacion.objects.filter(origen=Estacion.ORIGEN_OPEN_CHARGE_MAP).count()}")
        self.stdout.write(f"Cargadores totales: {Cargador.objects.count()}")

    def _sync_open_charge_map(self):
        try:
            call_command("sync_open_charge_map")
        except Exception as exc:  # noqa: BLE001
            self.stdout.write(self.style.WARNING(
                f"sync_open_charge_map fallo (continuo con seed): {exc}"
            ))

    # ── Usuario / Vehículo ───────────────────────────────────

    def _seed_usuario(self):
        user_model = get_user_model()
        usuario, _ = user_model.objects.get_or_create(
            username=DEMO_USERNAME,
            defaults={"email": DEMO_EMAIL, "first_name": "Demo", "last_name": "CargaYA"},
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

    # ── Estaciones Medellín ──────────────────────────────────

    def _seed_medellin_stations(self):
        for data in MEDELLIN_STATIONS:
            estacion, created = Estacion.objects.get_or_create(
                nombre=data["nombre"],
                operador=data["operador"],
                defaults={
                    "ubicacion": data["ubicacion"],
                    "horario": data["horario"],
                    "activa": True,
                    "latitud": data["latitud"],
                    "longitud": data["longitud"],
                },
            )
            if not created:
                estacion.ubicacion = data["ubicacion"]
                estacion.horario = data["horario"]
                estacion.activa = True
                estacion.latitud = data["latitud"]
                estacion.longitud = data["longitud"]
                estacion.save(update_fields=["ubicacion", "horario", "activa", "latitud", "longitud"])

            for c_data in data["cargadores"]:
                cargador, _ = Cargador.objects.get_or_create(
                    estacion=estacion,
                    potencia_kw=c_data["potencia_kw"],
                    defaults={
                        "tipos_conector": c_data["tipos_conector"],
                        "estado": EstadoCargador.DISPONIBLE,
                    },
                )
                cargador.tipos_conector = c_data["tipos_conector"]
                cargador.estado = EstadoCargador.DISPONIBLE
                cargador.save(update_fields=["tipos_conector", "estado"])

            status = "creada" if created else "actualizada"
            self.stdout.write(f"  Estación {status}: {estacion.nombre} (id={estacion.id})")

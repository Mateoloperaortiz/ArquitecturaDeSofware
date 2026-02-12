# Decisiones de Arquitectura (ADR Resumido)

> Navegacion: [[Home]] | [[Patrones-Usados]] | [[Diagrama-Clases]] | [[Diagrama-Secuencia]] | [[API-Gateway]] | [[Pruebas-y-Evidencias]]

## ADR-001: Service Layer para logica de negocio

- `Contexto`: las vistas DRF no deben concentrar reglas de estado ni transacciones.
- `Decision`: mover orquestacion a `ReservaService`, `SesionCargaService` y `CobroService`.
- `Impacto`: mayor testabilidad, menor duplicacion y mejor separacion por capas.
- `Evidencia`:
  - `reservas/application/reserva_service.py`
  - `operacion/application/sesion_carga_service.py`
  - `pagos/application/cobro_service.py`
  - `api/views.py`

## ADR-002: Modularizacion por dominio

- `Contexto`: el flujo de negocio cruza usuarios, reservas, operacion y pagos.
- `Decision`: dividir en apps Django por bounded context (`usuarios`, `reservas`, `operacion`, `pagos`, `api`, `shared`).
- `Impacto`: acoplamiento menor y ownership mas claro por modulo.
- `Evidencia`:
  - Estructura de carpetas en raiz del repositorio.
  - Modelos y servicios agrupados por dominio.

### Arbol de directorios

```
cargaya/                    # Proyecto Django (settings, urls, wsgi)
├── settings.py
├── urls.py
usuarios/                   # Bounded Context: identidad y vehiculos
├── models.py               #   Usuario (AUTH_USER_MODEL), Vehiculo
├── admin.py
reservas/                   # Bounded Context: ciclo de vida de reservas
├── models.py               #   Reserva (estado persistido)
├── domain/
│   └── reserva_builder.py  #   Builder con invariantes de creacion
├── application/
│   └── reserva_service.py  #   Orquestacion transaccional
├── management/commands/
│   └── procesar_no_show.py #   Comando operativo de no-show
operacion/                  # Bounded Context: estaciones y sesiones
├── models.py               #   Estacion, Cargador, SesionCarga (estado persistido)
├── application/
│   └── sesion_carga_service.py  # Cierre de sesion + cobros
pagos/                      # Bounded Context: facturacion
├── models.py               #   Cobro (estado persistido)
├── application/
│   └── cobro_service.py    #   Generacion y captura de cobros
├── infra/
│   ├── factory.py          #   PaymentGatewayFactory (MOCK/REAL)
│   ├── mock_pasarela.py
│   └── real_pasarela.py
api/                        # Capa de presentacion (DRF)
├── views.py                #   Vistas delgadas, delegan a servicios
├── serializers.py          #   Validacion de entrada/salida
├── dependencies.py         #   Contenedor DI ligero
├── urls.py                 #   Rutas /api/v1/
shared/                     # Kernel compartido
├── domain/
│   ├── enums.py            #   Enums de estado (Reserva, Cobro, etc.)
│   └── exceptions.py       #   Jerarquia DomainError
├── management/commands/
│   └── seed_demo_data.py   #   Semilla reproducible para demo
├── utils/
│   └── money.py            #   Utilidades de precision decimal
tests/                      # Todas las pruebas (fuera de apps)
├── test_reserva_builder.py
├── test_no_show.py
├── test_sesion_carga.py
├── test_api_flujo.py
├── test_payment_factory.py
├── test_seed_demo_data.py
docs/wiki/                  # Fuente de la wiki de GitHub
```

### Justificacion por capa

| Capa | Responsabilidad | Principio SOLID |
|---|---|---|
| `models.py` (dominio persistente) | Entidades, relaciones y estado persistido | SRP: persistencia separada de reglas de negocio |
| `domain/` | Logica de construccion e invariantes | OCP: nuevas validaciones sin modificar modelos |
| `application/` | Orquestacion transaccional entre entidades | SRP: servicios coordinan, no contienen reglas de estado |
| `infra/` | Adaptadores a sistemas externos (pasarelas) | DIP: servicios dependen de abstracciones, no de implementaciones |
| `api/` | Traduccion HTTP ↔ dominio | ISP: cada vista expone un solo caso de uso |
| `shared/` | Contratos transversales (enums, excepciones) | DRY: vocabulario unico compartido entre contextos |
| `tests/` | Verificacion centralizada | Separacion de concerns: tests fuera de codigo productivo |

### Beneficios medibles

- **Ownership**: cada bounded context puede asignarse a un equipo distinto.
- **Testabilidad**: servicios testeables en aislamiento con mock de dependencias.
- **Portabilidad**: cada app es candidata a microservicio sin refactor estructural.
- **Navegabilidad**: convencion `domain/ → application/ → infra/` permite localizar codigo por capa en O(1).

## ADR-003: Builder para creacion de reservas validas

- `Contexto`: la construccion de `Reserva` exige validaciones encadenadas.
- `Decision`: encapsular precondiciones en `ReservaBuilder`.
- `Impacto`: invariantes expresadas en un solo punto, con modelos Django sin metodos de negocio.
- `Evidencia`:
  - `reservas/domain/reserva_builder.py`
  - `tests/test_reserva_builder.py`

## ADR-004: Factory para pasarela de pago configurable

- `Contexto`: se requiere alternar backend de pagos real/simulado por entorno.
- `Decision`: usar `PaymentGatewayFactory` gobernado por `PAYMENT_BACKEND`.
- `Impacto`: despliegue flexible y pruebas desacopladas de proveedores externos.
- `Evidencia`:
  - `pagos/infra/factory.py`
  - `tests/test_payment_factory.py`

## ADR-005: Regla no-show como comando operativo

- `Contexto`: marcar no-show depende de tiempo y ventana de gracia.
- `Decision`: exponer proceso en `manage.py procesar_no_show` para ejecucion programada.
- `Impacto`: operacion simple (cron/scheduler) sin agregar infraestructura de colas en esta fase.
- `Evidencia`:
  - `reservas/management/commands/procesar_no_show.py`
  - `reservas/application/reserva_service.py`
  - `tests/test_no_show.py`

## ADR-008: Datos demo reproducibles para sustentacion

- `Contexto`: la demostracion de front-end y API requiere IDs estables sin carga manual via admin.
- `Decision`: agregar `python manage.py seed_demo_data` idempotente para usuario, vehiculo, estacion y cargador demo.
- `Impacto`: setup repetible en cualquier entorno sin duplicar datos.
- `Evidencia`:
  - `shared/management/commands/seed_demo_data.py`
  - `tests/test_seed_demo_data.py`

## ADR-006: Configuracion de tarifas y politicas via settings

- `Contexto`: tarifas y politicas cambian por ambiente y ciclo de negocio.
- `Decision`: parametrizar (`PENALIDAD_NO_SHOW`, `TARIFA_KWH`, `TARIFA_IDLE_POR_MINUTO`, `RESERVA_GRACIA_MINUTOS`, `UMBRAL_BLOQUEO_NO_SHOW`).
- `Impacto`: ajustes operativos sin cambios de codigo.
- `Evidencia`:
  - `cargaya/settings.py`
  - Uso en servicios y modelos (`reservas`, `operacion`, `usuarios`).

## ADR-007: Persistencia local para iteracion rapida

- `Contexto`: etapa inicial de desarrollo y validacion funcional.
- `Decision`: usar SQLite local, manteniendo diseño portable a PostgreSQL.
- `Impacto`: setup minimo para pruebas, con migraciones como contrato de evolucion.
- `Evidencia`:
  - Configuracion de DB en `cargaya/settings.py`
  - Migraciones en cada app (`*/migrations/`).

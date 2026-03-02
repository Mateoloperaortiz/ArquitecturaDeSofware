# Decisiones de Arquitectura (ADR Resumido)

> Navegacion: [[Home]] | [[Patrones-Usados]] | [[Diagrama-Clases]] | [[Diagrama-Secuencia]] | [[API-Gateway]] | [[Pruebas-y-Evidencias]]

## ADR-001: Service Layer para logica de negocio

- `Por que lo hicimos`: notamos que si la logica de negocio quedaba en las vistas DRF, todo se iba a complicar: las vistas concentrarian reglas de estado, transacciones y validaciones mezcladas.
- `Que decidimos`: mover la orquestacion a `ReservaService`, `SesionCargaService` y `CobroService`, dejando las vistas lo mas delgadas posible.
- `Que ganamos`: podemos testear cada servicio por separado sin levantar todo el stack HTTP, hay menos duplicacion y la separacion por capas queda clara.
- `Evidencia`:
  - `reservas/application/reserva_service.py`
  - `operacion/application/sesion_carga_service.py`
  - `pagos/application/cobro_service.py`
  - `api/views.py`

## ADR-002: Modularizacion por dominio

- `Por que lo hicimos`: el flujo de negocio cruza usuarios, reservas, operacion y pagos. Si todo estaba junto, cualquier cambio en una parte podia romper otra.
- `Que decidimos`: dividir en apps Django por bounded context (`usuarios`, `reservas`, `operacion`, `pagos`, `api`, `shared`).
- `Que ganamos`: menos acoplamiento y cada modulo tiene una responsabilidad clara. Ademas, si en el futuro quisieramos separar en microservicios, la estructura ya esta lista.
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

- `Por que lo hicimos`: crear una `Reserva` no es solo guardar datos — hay varias validaciones encadenadas que deben cumplirse antes de que la reserva sea valida. Si esas validaciones quedaban dispersas, era facil que alguna se saltara.
- `Que decidimos`: encapsular todas las precondiciones en `ReservaBuilder`, de forma que no se pueda crear una reserva invalida.
- `Que ganamos`: las invariantes estan expresadas en un solo lugar, y los modelos Django no se llenan de logica de negocio.
- `Evidencia`:
  - `reservas/domain/reserva_builder.py`
  - `tests/test_reserva_builder.py`

## ADR-004: Factory para pasarela de pago configurable

- `Por que lo hicimos`: necesitabamos poder alternar entre una pasarela de pago real y una simulada segun el entorno (desarrollo, pruebas, produccion) sin tocar el codigo de negocio.
- `Que decidimos`: usar `PaymentGatewayFactory` que decide que pasarela instanciar segun la variable de entorno `PAYMENT_BACKEND`.
- `Que ganamos`: podemos hacer pruebas con `MOCK` sin depender de un proveedor externo, y cambiar a `REAL` en produccion con solo cambiar una variable.
- `Evidencia`:
  - `pagos/infra/factory.py`
  - `tests/test_payment_factory.py`

## ADR-005: Regla no-show como comando operativo

- `Por que lo hicimos`: marcar las reservas como no-show depende de la hora actual y una ventana de gracia. No queriamos agregar un scheduler o infraestructura de colas en esta etapa.
- `Que decidimos`: exponer el proceso como `manage.py procesar_no_show` para que se pueda ejecutar como tarea programada (cron) cuando sea necesario.
- `Que ganamos`: la operacion es simple de ejecutar y de testear, sin agregar dependencias externas.
- `Evidencia`:
  - `reservas/management/commands/procesar_no_show.py`
  - `reservas/application/reserva_service.py`
  - `tests/test_no_show.py`

## ADR-006: Datos demo reproducibles para sustentacion

- `Por que lo hicimos`: para la demo del frontend y la API necesitabamos IDs estables sin tener que cargar datos manualmente desde el admin cada vez que reiniciabamos la base de datos.
- `Que decidimos`: agregar `python manage.py seed_demo_data`, un comando idempotente que crea el usuario, vehiculo, estacion y cargador de demo.
- `Que ganamos`: setup repetible en cualquier entorno sin duplicar datos ni perder tiempo configurando la demo a mano.
- `Evidencia`:
  - `shared/management/commands/seed_demo_data.py`
  - `tests/test_seed_demo_data.py`

## ADR-007: Configuracion de tarifas y politicas via settings

- `Por que lo hicimos`: las tarifas y politicas pueden cambiar entre ambientes o ciclos del negocio. No queriamos hardcodear esos valores en el codigo.
- `Que decidimos`: parametrizar todo (`PENALIDAD_NO_SHOW`, `TARIFA_KWH`, `TARIFA_IDLE_POR_MINUTO`, `RESERVA_GRACIA_MINUTOS`, `UMBRAL_BLOQUEO_NO_SHOW`) en `settings.py`.
- `Que ganamos`: se pueden ajustar las tarifas sin tocar el codigo, lo que es util tanto para pruebas como para cambios operativos.
- `Evidencia`:
  - `cargaya/settings.py`
  - Uso en servicios y modelos (`reservas`, `operacion`, `usuarios`).

## ADR-008: Persistencia local para iteracion rapida

- `Por que lo hicimos`: en esta etapa del proyecto priorizamos iterar rapido y validar el funcionamiento del dominio antes de preocuparnos por infraestructura de base de datos.
- `Que decidimos`: usar SQLite local, pero manteniendo el diseño portable a PostgreSQL (sin queries especificas de SQLite).
- `Que ganamos`: setup minimo, sin necesidad de instalar ni configurar un servidor de base de datos. Las migraciones de Django sirven como contrato de evolucion del modelo.
- `Evidencia`:
  - Configuracion de DB en `cargaya/settings.py`
  - Migraciones en cada app (`*/migrations/`).

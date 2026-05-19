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
├── domain/
│   └── horario.py          #   estacion_esta_abierta() — validacion de horario
├── application/
│   └── sesion_carga_service.py  # Cierre de sesion + cobros
pagos/                      # Bounded Context: facturacion
├── models.py               #   Cobro (estado persistido)
├── application/
│   └── cobro_service.py    #   Generacion, captura y reembolso de cobros
├── infra/
│   ├── pasarela.py         #   PasarelaPago (ABC) — contrato de pasarela
│   ├── factory.py          #   PaymentGatewayFactory (MOCK/REAL)
│   ├── mock_pasarela.py    #   Implementacion mock para dev/tests
│   └── real_pasarela.py    #   Stub para pasarela real
api/                        # Capa de presentacion (DRF)
├── views.py                #   Vistas delgadas + fallback local de handlers
├── serializers.py          #   Validacion de entrada/salida
├── dependencies.py         #   Contenedor DI ligero
├── urls.py                 #   Rutas /api/v1/
services/                   # Microservicios Flask por bounded context
├── reservas_service/       #   Disponibilidad y ciclo de reservas
├── operacion_service/      #   Estaciones y sesiones
├── pagos_service/          #   Cobros e internal API
├── integraciones_service/  #   System-info, aliado y Open Charge Map
├── usuarios_service/       #   Estado de cuenta del usuario demo
└── common/                 #   Contratos, bootstrap, HTTP, i18n y eventos
shared/                     # Kernel compartido
├── domain/
│   ├── enums.py            #   Enums de estado (Reserva, Cobro, Sesion, etc.)
│   └── exceptions.py       #   Jerarquia DomainError → NotFoundError, ConflictError, ValidationError
├── management/commands/
│   └── seed_demo_data.py   #   Semilla reproducible (10 estaciones Medellin)
├── utils/
│   ├── money.py            #   decimalize() — precision decimal
│   └── dates.py            #   parse_iso_datetime() — parseo robusto de ISO 8601
├── views.py                #   Vista home() para panel web
├── templates/shared/
│   └── index.html          #   Template del panel web interactivo
├── static/shared/
│   ├── app.js              #   Logica del wizard, mapa Leaflet, llamadas API
│   └── app.css             #   Estilos del panel (Glassmorphism, animaciones)
tests/                      # Todas las pruebas (fuera de apps)
├── test_reserva_builder.py
├── test_no_show.py
├── test_sesion_carga.py
├── test_api_flujo.py
├── test_payment_factory.py
├── test_seed_demo_data.py
docs/wiki/                  # Fuente de la wiki de GitHub
scripts/
├── compile_locale.py       # Compila gettext en contenedores
├── publish_wiki.sh         # Script manual para publicar wiki
└── verify_entrega2.sh      # Verificador local/EC2 de la entrega
```

### Justificacion por capa

| Capa | Responsabilidad | Principio SOLID |
|---|---|---|
| `models.py` (dominio persistente) | Entidades, relaciones y estado persistido | SRP: persistencia separada de reglas de negocio |
| `domain/` | Logica de construccion, invariantes y reglas puras | OCP: nuevas validaciones sin modificar modelos |
| `application/` | Orquestacion transaccional entre entidades | SRP: servicios coordinan, no contienen reglas de estado |
| `infra/` | Adaptadores a sistemas externos (pasarelas) | DIP: servicios dependen de abstracciones, no de implementaciones |
| `api/` | Traduccion HTTP ↔ dominio | ISP: cada vista expone un solo caso de uso |
| `shared/` | Contratos transversales (enums, excepciones, utilidades) | DRY: vocabulario unico compartido entre contextos |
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
- `Validaciones implementadas`:
  - Campos requeridos (usuario, vehiculo, cargador, ventana)
  - Ventana valida (inicio < fin, inicio en el futuro)
  - Usuario habilitado (cuenta activa, strikes < umbral)
  - Vehiculo pertenece al usuario
  - Estacion abierta en la franja y conector compatible
  - Sin solapamiento con reservas existentes
- `Evidencia`:
  - `reservas/domain/reserva_builder.py`
  - `tests/test_reserva_builder.py`

## ADR-004: Factory para pasarela de pago configurable

- `Por que lo hicimos`: necesitabamos poder alternar entre una pasarela de pago real y una simulada segun el entorno (desarrollo, pruebas, produccion) sin tocar el codigo de negocio.
- `Que decidimos`: usar `PaymentGatewayFactory` que decide que pasarela instanciar segun la variable de entorno `PAYMENT_BACKEND`. `CobroService` depende de la abstraccion `PasarelaPago` (ABC con metodos `autorizar`, `capturar`, `reembolsar`), no de las implementaciones concretas.
- `Que ganamos`: podemos hacer pruebas con `MOCK` sin depender de un proveedor externo, y cambiar a `REAL` en produccion con solo cambiar una variable.
- `Evidencia`:
  - `pagos/infra/pasarela.py` — Contrato abstracto `PasarelaPago`
  - `pagos/infra/factory.py` — `PaymentGatewayFactory`
  - `pagos/infra/mock_pasarela.py` — Implementacion mock
  - `pagos/infra/real_pasarela.py` — Stub para produccion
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
- `Que decidimos`: agregar `python manage.py seed_demo_data`, un comando idempotente que crea el usuario demo, vehiculo, y 10 estaciones de carga en Medellin y area metropolitana con 26 cargadores de distintas potencias y tipos de conector.
- `Que ganamos`: setup repetible en cualquier entorno sin duplicar datos ni perder tiempo configurando la demo a mano.
- `Evidencia`:
  - `shared/management/commands/seed_demo_data.py`
  - `tests/test_seed_demo_data.py`

## ADR-007: Configuracion de tarifas y politicas via settings

- `Por que lo hicimos`: las tarifas y politicas pueden cambiar entre ambientes o ciclos del negocio. No queriamos hardcodear esos valores en el codigo.
- `Que decidimos`: parametrizar todo en `settings.py`, leido desde variables de entorno.
- `Variables configurables`:
  - `PENALIDAD_NO_SHOW` (default: 12000)
  - `TARIFA_KWH` (default: 1200)
  - `TARIFA_IDLE_POR_MINUTO` (default: 250)
  - `RESERVA_GRACIA_MINUTOS` (default: 10)
  - `IDLE_TOLERANCIA_MINUTOS` (default: 5)
  - `UMBRAL_BLOQUEO_NO_SHOW` (default: 3)
  - `PAYMENT_BACKEND` (default: MOCK)
- `Que ganamos`: se pueden ajustar las tarifas sin tocar el codigo, lo que es util tanto para pruebas como para cambios operativos.
- `Evidencia`:
  - `cargaya/settings.py`
  - Uso en servicios y modelos (`reservas`, `operacion`, `usuarios`).

## ADR-008: Persistencia local para iteracion rapida

- `Por que lo hicimos`: en esta etapa del proyecto priorizamos iterar rapido y validar el funcionamiento del dominio antes de preocuparnos por infraestructura de base de datos.
- `Que decidimos`: usar SQLite local, pero manteniendo el diseno portable a PostgreSQL (sin queries especificas de SQLite).
- `Que ganamos`: setup minimo, sin necesidad de instalar ni configurar un servidor de base de datos. Las migraciones de Django sirven como contrato de evolucion del modelo.
- `Evidencia`:
  - Configuracion de DB en `cargaya/settings.py`
  - Migraciones en cada app (`*/migrations/`).

## ADR-009: Panel web interactivo como frontend de demo

- `Por que lo hicimos`: necesitabamos una forma visual de demostrar el flujo completo de reserva, check-in, sesion de carga y cobro durante la sustentacion. La API REST por si sola no permite evaluar la experiencia de usuario.
- `Que decidimos`: construir un panel web como wizard de 5 pasos integrado en la app `shared`, usando templates Django, JavaScript vanilla y CSS con estetica Glassmorphism. El panel consume la API REST interna y agrega un mapa de estaciones con Leaflet.
- `Que ganamos`: el flujo end-to-end es demostrable sin herramientas externas (Postman, curl), y la separacion frontend (HTML/JS/CSS) ↔ backend (API DRF) muestra la arquitectura en accion.
- `Evidencia`:
  - `shared/views.py` — Vista `home()` que renderiza el panel
  - `shared/templates/shared/index.html` — Template con wizard de 5 pasos
  - `shared/static/shared/app.js` — Logica del wizard, llamadas API, mapa Leaflet
  - `shared/static/shared/app.css` — Estilos (Glassmorphism, animaciones, responsive)
  - `cargaya/urls.py` — Ruta raiz `path("", home, name="home")`
  - `api/views.py` — vistas delgadas que consumen handlers o reenvian al microservicio
  - `services/usuarios_service/` — estado de cuenta extraido del BFF

## ADR-010: Strangler Pattern con microservicios Flask

- `Por que lo hicimos`: la Entrega 2 exige evolucionar el monolito sin reescribir todo el dominio. El riesgo era duplicar reglas de negocio o romper el flujo completo.
- `Que decidimos`: extraer rutas por bounded context a servicios Flask (`reservas`, `operacion`, `pagos`, `integraciones`, `usuarios`) y mantener Django como BFF/fachada. Los handlers se comparten entre DRF y Flask para conservar contratos y pruebas.
- `Que ganamos`: cada ruta critica puede entrar por Nginx al microservicio correspondiente, mientras las pruebas siguen ejecutando los handlers en proceso contra la base de test.
- `Evidencia`:
  - `services/reservas_service/`
  - `services/operacion_service/`
  - `services/pagos_service/`
  - `services/integraciones_service/`
  - `services/usuarios_service/`
  - `shared/service_gateway.py`

## ADR-011: Nginx como API Gateway

- `Por que lo hicimos`: necesitabamos un punto unico de entrada para EC2, evitando exponer puertos internos y permitiendo enrutar por prefijo.
- `Que decidimos`: usar Nginx en Docker Compose, con health check y ruteo a `web-bff`, `reservas-service`, `operacion-service`, `pagos-service`, `integraciones-service` y `usuarios-service`.
- `Que ganamos`: el cliente solo conoce `http://<IP_ELASTICA>/`; internamente podemos mover rutas entre Django y Flask sin cambiar URLs publicas.
- `Evidencia`:
  - `docker/nginx.conf`
  - `docker-compose.yml`

## ADR-012: Redis/Celery para eventos y resiliencia

- `Por que lo hicimos`: no-show, reportes y calentamiento de cache no deben bloquear el flujo principal de usuario.
- `Que decidimos`: agregar Redis como broker/cache y Celery worker/beat para eventos de dominio, tareas periodicas y reportes operativos.
- `Que ganamos`: los eventos (`reserva.confirmada`, `reserva.cancelada`, `sesion.finalizada`) se publican de forma tolerante a fallos; si el broker falla, el flujo principal continua.
- `Evidencia`:
  - `cargaya/celery.py`
  - `shared/tasks.py`
  - `services/common/events.py`
  - `docker-compose.yml`

## ADR-013: Adapter para integraciones externas

- `Por que lo hicimos`: el consumo del aliado y de Open Charge Map no debe contaminar handlers ni vistas con detalles de HTTP, llaves o formatos externos.
- `Que decidimos`: introducir ports/adapters en `services/integraciones_service/adapters.py`. Los handlers dependen de protocolos (`AllyServicePort`, `ChargingStationsPort`) y reciben adapters inyectables.
- `Que ganamos`: cumplimos inversion de dependencias, normalizamos el contrato externo al formato interno y podemos probar integraciones sin llamadas reales a internet.
- `Evidencia`:
  - `services/integraciones_service/adapters.py`
  - `services/integraciones_service/handlers.py`
  - `tests/test_microservice_contracts.py`

## ADR-014: Bono de excelencia por migracion completa de APIs de negocio

- `Por que lo hicimos`: el bono exige ir mas alla del minimo y migrar una porcion sustancial de la logica a microservicios funcionales e independientes.
- `Que decidimos`: servir todas las APIs publicas de negocio mediante microservicios Flask detras de Nginx. Django conserva UI, admin, BFF y fallback de pruebas, pero no es el destino publico de esas APIs cuando `SERVICE_PROXY_ENABLED=1`.
- `Que ganamos`: la entrega demuestra mas del 70% requerido; `system-info` reporta `business_api_migration_percentage=100` y el script `scripts/verify_entrega2.sh` valida la evidencia contra local o EC2.
- `Evidencia`:
  - `docker/nginx.conf`
  - `docker-compose.yml`
  - `services/usuarios_service/`
  - `services/integraciones_service/handlers.py`
  - `tests/test_microservice_contracts.py`

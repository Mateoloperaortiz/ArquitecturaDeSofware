# API Gateway — Estrategia y Preparacion

> Navegacion: [[Home]] | [[Decisiones-Arquitectura]] | [[Patrones-Usados]] | [[Diagrama-Clases]] | [[Pruebas-y-Evidencias]] | [[Diagrama-Secuencia]]

## Por que un API Gateway

Un API Gateway actua como punto unico de entrada para todos los clientes, proporcionando enrutamiento, autenticacion centralizada, rate limiting y observabilidad. CargaYA, aunque hoy es un monolito Django, fue disenado con principios que facilitan la adopcion futura de un gateway sin refactor estructural.

## Principios ya implementados

| # | Principio | Evidencia en CargaYA |
|---|---|---|
| 1 | **Endpoints stateless** | Las vistas DRF no almacenan estado en sesion; cada request es autocontenido. |
| 2 | **Prefijo versionado** | Todas las rutas estan bajo `/api/v1/`, permitiendo coexistencia de versiones. |
| 3 | **Bounded contexts como microservicios potenciales** | Apps Django (`usuarios`, `reservas`, `operacion`, `pagos`) son modulos independientes con modelos y servicios propios. |
| 4 | **Inyeccion de dependencias desacoplada** | `api/dependencies.py` centraliza la construccion del grafo de servicios; reemplazar una implementacion no requiere tocar vistas. |
| 5 | **Respuestas JSON con codigos HTTP semanticos** | `_error_response()` traduce `NotFoundError` → 404, `ConflictError` → 409, `ValidationError` → 400; los clientes pueden reaccionar por codigo. |
| 6 | **Configuracion externalizada** | Tarifas, umbrales y backend de pago se leen de variables de entorno (`settings.py`), compatible con cualquier orquestador (Docker, K8s). |

## Vision de escalabilidad

```mermaid
flowchart TB
    subgraph Clientes
        App[App Movil]
        Web[App Web]
    end

    subgraph Gateway["API Gateway"]
        direction TB
        Auth[Autenticacion / JWT]
        RL[Rate Limiting]
        Router[Enrutamiento por prefijo]
    end

    subgraph Servicios["Microservicios"]
        direction TB
        SvcUsuarios[Servicio Usuarios<br/>/api/v1/usuarios]
        SvcReservas[Servicio Reservas<br/>/api/v1/reservas]
        SvcOperacion[Servicio Operacion<br/>/api/v1/sesiones]
        SvcPagos[Servicio Pagos<br/>/api/v1/cobros]
    end

    App --> Gateway
    Web --> Gateway
    Auth --> RL --> Router
    Router --> SvcUsuarios
    Router --> SvcReservas
    Router --> SvcOperacion
    Router --> SvcPagos
```

## Ruta de migracion sugerida

### Fase 1: Monolito actual (estado actual)

- Django sirve todo bajo `/api/v1/`.
- Un solo proceso, una sola base de datos SQLite/PostgreSQL.
- Ideal para iteracion rapida y validacion funcional.

### Fase 2: Gateway frontal

- Desplegar un API Gateway (Kong, AWS API Gateway, Nginx + Lua) delante del monolito.
- El gateway maneja autenticacion JWT, rate limiting y logging centralizado.
- El monolito sigue sirviendo todos los endpoints sin cambios.

### Fase 3: Extraccion gradual

- Extraer el bounded context con menor acoplamiento primero (sugerido: `pagos`).
- El gateway enruta `/api/v1/cobros` al nuevo servicio; el resto sigue en el monolito.
- Comunicacion entre servicios via eventos o HTTP interno.

### Fase 4: Servicios independientes

- Cada bounded context corre como servicio autonomo.
- El gateway enruta por prefijo y aplica politicas por servicio.
- Base de datos por servicio (database-per-service pattern).

## Mapeo de apps actuales a microservicios

| App Django | Microservicio | Prefijo API | Responsabilidad |
|---|---|---|---|
| `usuarios` | Servicio Usuarios | `/api/v1/usuarios` | Registro, autenticacion, vehiculos |
| `reservas` | Servicio Reservas | `/api/v1/reservas`, `/api/v1/disponibilidad` | Ciclo de vida de reservas, no-show |
| `operacion` | Servicio Operacion | `/api/v1/sesiones` | Estaciones, cargadores, sesiones de carga |
| `pagos` | Servicio Pagos | `/api/v1/cobros` | Cobros, pasarela, reembolsos |
| `shared` | Libreria compartida | — | Enums, excepciones, utilidades (paquete pip interno) |

## Beneficios esperados del gateway

- **Seguridad centralizada**: autenticacion y autorizacion en un solo punto.
- **Observabilidad**: metricas, trazas y logs unificados por request.
- **Resiliencia**: circuit breaker y retry por servicio.
- **Evolucion independiente**: cada servicio despliega a su propio ritmo.
- **Compatibilidad hacia atras**: versionado de API sin impacto en clientes existentes.

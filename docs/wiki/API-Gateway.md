# API Gateway — Vision Futura

> Navegacion: [[Home]] | [[Decisiones-Arquitectura]] | [[Patrones-Usados]] | [[Diagrama-Clases]] | [[Pruebas-y-Evidencias]] | [[Diagrama-Secuencia]]

> **Nota**: Esta pagina documenta una vision de escalabilidad futura, no el estado actual del sistema. Hoy CargaYA es un monolito Django y no tiene un API Gateway desplegado. Lo que describimos aca es como lo pensamos para el futuro si el proyecto creciera.

## Por que pensamos en un API Gateway

Un API Gateway actuaria como punto unico de entrada para todos los clientes, manejando enrutamiento, autenticacion centralizada, rate limiting y observabilidad. Aunque hoy tenemos un monolito Django, lo disenamos con principios que facilitarian adoptar un gateway en el futuro sin tener que hacer un refactor estructural grande.

## Principios que ya implementamos pensando en esto

| # | Principio | Como lo aplicamos en CargaYA |
|---|---|---|
| 1 | **Endpoints stateless** | Las vistas DRF no guardan estado en sesion; cada request es autocontenido, lo que facilita escalar horizontalmente. |
| 2 | **Prefijo versionado** | Todas las rutas estan bajo `/api/v1/`, lo que permite agregar `/api/v2/` en el futuro sin romper clientes existentes. |
| 3 | **Bounded contexts como microservicios potenciales** | Cada app Django (`usuarios`, `reservas`, `operacion`, `pagos`) tiene sus propios modelos, servicios y logica de dominio — si en el futuro quisieramos separarlos, la estructura ya esta lista. |
| 4 | **Inyeccion de dependencias desacoplada** | `api/dependencies.py` centraliza la construccion del grafo de servicios; reemplazar una implementacion no requiere tocar las vistas. |
| 5 | **Respuestas JSON con codigos HTTP semanticos** | `_error_response()` traduce `NotFoundError` → 404, `ConflictError` → 409, `ValidationError` → 400; los clientes pueden reaccionar por codigo sin parsear mensajes de error. |
| 6 | **Configuracion externalizada** | Tarifas, umbrales y backend de pago se leen de variables de entorno (`settings.py`), lo que es compatible con Docker, K8s o cualquier orquestador. |
| 7 | **Abstraccion de infraestructura** | `PasarelaPago` (ABC) permite cambiar la pasarela de pago sin modificar la logica de cobros, facilitando la transicion a servicios independientes. |

## Como lo vemos escalando en el futuro

```mermaid
flowchart TB
    subgraph Clientes
        App[App Movil]
        Web[App Web / Panel CargaYA]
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

## Ruta de migracion que pensamos

### Fase 1: Monolito actual (donde estamos hoy)

- Django sirve todo bajo `/api/v1/` (9 endpoints) + panel web en `/`.
- Un solo proceso, una sola base de datos SQLite/PostgreSQL.
- Es lo que tenemos ahora — ideal para iterar rapido y validar que el dominio funcione.

### Fase 2: Gateway frontal

- Desplegar un API Gateway (Kong, AWS API Gateway, Nginx + Lua) delante del monolito.
- El gateway maneja autenticacion JWT, rate limiting y logging centralizado.
- El monolito seguiria sirviendo todos los endpoints sin cambios — solo cambia quien esta adelante.

### Fase 3: Extraccion gradual

- Empezar por el bounded context con menor acoplamiento (nosotros sugeriamos `pagos`).
- El gateway enrutaria `/api/v1/cobros` al nuevo servicio; el resto seguiria en el monolito.
- Comunicacion entre servicios via eventos o HTTP interno.

### Fase 4: Servicios independientes

- Cada bounded context correria como servicio autonomo.
- El gateway enrutaria por prefijo y aplicaria politicas por servicio.
- Base de datos por servicio (database-per-service pattern).

## Mapeo de apps actuales a microservicios

| App Django | Microservicio | Prefijo API | Responsabilidad |
|---|---|---|---|
| `usuarios` | Servicio Usuarios | `/api/v1/usuarios`, `/api/v1/cuenta` | Registro, autenticacion, vehiculos, estado de cuenta |
| `reservas` | Servicio Reservas | `/api/v1/reservas`, `/api/v1/disponibilidad` | Ciclo de vida de reservas, no-show |
| `operacion` | Servicio Operacion | `/api/v1/sesiones` | Estaciones, cargadores, sesiones de carga |
| `pagos` | Servicio Pagos | `/api/v1/cobros` | Cobros, pasarela, reembolsos |
| `shared` | Libreria compartida | — | Enums, excepciones, utilidades (paquete pip interno) |

## Que ganariamos con el gateway

- **Seguridad centralizada**: autenticacion y autorizacion en un solo punto — no hay que replicarla en cada servicio.
- **Observabilidad**: metricas, trazas y logs unificados por request, sin instrumentar cada servicio por separado.
- **Resiliencia**: circuit breaker y retry por servicio, manejados desde el gateway.
- **Evolucion independiente**: cada servicio podria desplegarse a su propio ritmo sin afectar a los demas.
- **Compatibilidad hacia atras**: el versionado de API (`/v1/`, `/v2/`) lo maneja el gateway, sin impacto en clientes existentes.

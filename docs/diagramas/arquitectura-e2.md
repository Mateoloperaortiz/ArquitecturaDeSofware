# Diagrama de Arquitectura — Entregable 2

> Migración a microservicios + Nginx API Gateway + Celery/Redis + AWS Academy.

## Vista general del despliegue

```mermaid
flowchart LR
    %% Cliente
    User([Usuario / Profesor]) -->|HTTP 80| EIP

    subgraph AWS["AWS Academy · EC2 t3.medium · us-east-1"]
        EIP[(Elastic IP)] --> Nginx

        subgraph DockerNet["Red Docker (cargaya_default)"]
            Nginx{{Nginx 1.27\nAPI Gateway · puerto 80}}

            subgraph BFF["BFF / Django"]
                WebBFF[Django 6.0\nweb-bff:8000]
            end

            subgraph Microservicios["Microservicios Flask"]
                ReservasSvc[reservas-service:5001]
                OperacionSvc[operacion-service:5002]
                PagosSvc[pagos-service:5003]
                IntegSvc[integraciones-service:5004]
                UsuariosSvc[usuarios-service:5005]
            end

            subgraph Async["Procesos asíncronos"]
                CeleryWorker[celery-worker]
                CeleryBeat[celery-beat]
            end

            subgraph Datos["Persistencia"]
                Postgres[(PostgreSQL 16)]
                Redis[(Redis 7)]
            end
        end
    end

    OCM[/Open Charge Map\nAPI tercero/]:::external
    Aliado[/Servicio del equipo aliado\n/api/v1/system-info/]:::external

    Nginx -->|/, /admin, /static| WebBFF
    Nginx -->|/api/v1/disponibilidad, /api/v1/reservas*| ReservasSvc
    Nginx -->|/api/v1/estaciones, /api/v1/sesiones*| OperacionSvc
    Nginx -->|/api/v1/cobros| PagosSvc
    Nginx -->|/api/v1/system-info\n/api/v1/integraciones/*| IntegSvc
    Nginx -->|/api/v1/auth/*, /api/v1/usuarios/*| UsuariosSvc

    WebBFF -.->|forward_request| ReservasSvc
    WebBFF -.->|forward_request| OperacionSvc
    WebBFF -.->|forward_request| PagosSvc
    WebBFF -.->|forward_request| IntegSvc
    WebBFF -.->|forward_request + JWT| UsuariosSvc

    ReservasSvc -->|HTTP /internal/usuarios/<id>/strikes| UsuariosSvc
    ReservasSvc -->|HTTP /internal/cobros| PagosSvc

    ReservasSvc --> Postgres
    OperacionSvc --> Postgres
    PagosSvc --> Postgres
    IntegSvc --> Redis
    UsuariosSvc --> Postgres
    WebBFF --> Postgres

    WebBFF -->|publish_event| Redis
    CeleryWorker -->|consume| Redis
    CeleryBeat -->|schedule| Redis
    CeleryWorker --> Postgres

    IntegSvc -->|Adapter OpenChargeMap| OCM
    IntegSvc -->|Adapter AllyService| Aliado

    classDef external stroke-dasharray: 5 5,fill:#fff7e6,stroke:#c98200
```

## Componentes y responsabilidades

| Componente | Tecnología | Puerto | Responsabilidad |
|---|---|---|---|
| Nginx | nginx:1.27-alpine | **80 (público)** | API Gateway, ruteo por prefijo, gzip, healthcheck |
| web-bff | Django 6.0 + Gunicorn | 8000 (interno) | UI/SPA, BFF, admin, orquesta DRF → microservicios |
| reservas-service | Flask 3 + Gunicorn | 5001 | Disponibilidad, ciclo reservas, no-show |
| operacion-service | Flask 3 + Gunicorn | 5002 | Estaciones, cargadores, sesiones de carga |
| pagos-service | Flask 3 + Gunicorn | 5003 | Cobros, idempotencia, gateway de pagos |
| integraciones-service | Flask 3 + Gunicorn | 5004 | system-info, ally adapter, OpenChargeMap |
| **usuarios-service** ⭐ | Flask 3 + Gunicorn | **5005** | Auth (JWT), perfil, vehículos, métodos de pago, strikes |
| celery-worker | Celery 5.6 + Redis | — | Eventos, no-show, reportes operativos |
| celery-beat | Celery beat | — | Programación de tareas periódicas |
| postgres | postgres:16-alpine | 5432 (interno) | Persistencia compartida |
| redis | redis:7-alpine | 6379 (interno) | Broker, cache, locks |

⭐ Servicio nuevo creado durante el Entregable 2 para alcanzar el bono de migración >70%.

## Flujos clave

### Reserva con no-show distribuido

```mermaid
sequenceDiagram
    participant U as Usuario
    participant N as Nginx
    participant D as web-bff (Django)
    participant R as reservas-service
    participant US as usuarios-service
    participant P as pagos-service
    participant C as celery-worker
    participant DB as PostgreSQL

    U->>N: POST /api/v1/reservas (Bearer JWT)
    N->>D: proxy_pass
    D->>R: forward_request POST /api/v1/reservas
    R->>DB: INSERT reserva (PENDIENTE)
    R-->>D: 201 reserva
    D-->>U: 201 reserva

    Note over C: Beat ejecuta cada 5 min
    C->>R: process_no_show_overdue()
    R->>DB: SELECT reservas CONFIRMADA vencidas
    R->>R: marca NO_SHOW
    R->>US: POST /internal/usuarios/{id}/strikes
    US->>DB: UPDATE strikes + estado_cuenta
    US-->>R: 200 {strikes, estado}
    R->>P: POST /internal/cobros (NO_SHOW)
    P-->>R: 201 cobro
    R->>C: publish_event reserva.no_show
```

### Autenticación con JWT

```mermaid
sequenceDiagram
    participant U as Usuario
    participant N as Nginx
    participant US as usuarios-service
    participant DB as PostgreSQL

    U->>N: POST /api/v1/auth/registro
    N->>US: proxy_pass
    US->>DB: INSERT Usuario (password hash)
    US-->>U: 201 {access_token, refresh_token, user}

    U->>N: GET /api/v1/usuarios/me\nAuthorization: Bearer <access>
    N->>US: proxy_pass (Authorization forwarded)
    US->>US: decode_token + validar firma HS256
    US->>DB: SELECT Usuario
    US-->>U: 200 perfil
```

## Patrones aplicados

- **Strangler Fig**: el monolito Django delega progresivamente a microservicios Flask vía `shared/service_gateway.py`. El feature flag `SERVICE_PROXY_ENABLED` permite alternar entre delegación HTTP (producción) y handlers in-process (tests/dev).
- **API Gateway**: Nginx concentra la entrada y rutea por prefijo, oculta los puertos internos y permite gzip + límites globales.
- **Adapter + Dependency Inversion**: `services/integraciones_service/adapters.py` define `AllyServicePort` y `ChargingStationsPort` (Protocol) con factory para inyección. Permite reemplazar el cliente HTTP por mocks en tests.
- **Async messaging**: Redis como broker, Celery con `@shared_task` y Beat con 3 tareas periódicas (`process_no_show_reservations`, `warm_external_integrations_cache`, `generate_operational_report`).
- **JWT stateless**: `usuarios_service` emite tokens HS256; el BFF reenvía la cabecera `Authorization` sin guardar sesión.

## Referencias cruzadas

- Configuración Nginx: [`docker/nginx.conf`](../../docker/nginx.conf)
- Gateway de servicios: [`shared/service_gateway.py`](../../shared/service_gateway.py)
- Definición Compose: [`docker-compose.yml`](../../docker-compose.yml)
- Métrica del bono de migración: [`migracion-bono.md`](../migracion-bono.md)
- Guía de deploy AWS: [`aws-deploy.md`](../aws-deploy.md)

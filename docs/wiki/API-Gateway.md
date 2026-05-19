# API Gateway y Despliegue AWS

> Navegacion: [[Home]] | [[Decisiones-Arquitectura]] | [[Patrones-Usados]] | [[Diagrama-Clases]] | [[Pruebas-y-Evidencias]] | [[Diagrama-Secuencia]]

## Estado actual

CargaYA ya no se ejecuta como un monolito puro. Para la Entrega 2 se implemento una arquitectura hibrida desplegable en AWS Academy EC2 con Docker Compose. Nginx es el punto unico de entrada y enruta cada prefijo hacia Django o hacia los microservicios Flask extraidos mediante Strangler Pattern. Para el bono, las APIs publicas de negocio quedan en Flask y Django queda como BFF/UI/admin.

## Diagrama de despliegue

```mermaid
flowchart TB
    User["Usuario / Navegador"] --> ElasticIp["IP elastica AWS EC2:80"]

    subgraph EC2["Instancia EC2 - AWS Academy"]
        Nginx["Nginx API Gateway"]
        Web["web-bff\nDjango + DRF + Gunicorn"]
        Reservas["reservas-service\nFlask + Gunicorn"]
        Operacion["operacion-service\nFlask + Gunicorn"]
        Pagos["pagos-service\nFlask + Gunicorn"]
        Integraciones["integraciones-service\nFlask + Gunicorn"]
        Usuarios["usuarios-service\nFlask + Gunicorn"]
        CeleryWorker["celery-worker"]
        CeleryBeat["celery-beat"]
        Redis["Redis\nBroker + cache"]
        Postgres["PostgreSQL 16"]
    end

    Aliado["Servicio equipo aliado"] --> Integraciones
    OCM["Open Charge Map API"] --> Integraciones

    ElasticIp --> Nginx
    Nginx --> Web
    Nginx --> Reservas
    Nginx --> Operacion
    Nginx --> Pagos
    Nginx --> Integraciones
    Nginx --> Usuarios

    Web --> Reservas
    Web --> Operacion
    Web --> Pagos
    Web --> Integraciones
    Web --> Usuarios

    Reservas --> Pagos
    Operacion --> Pagos

    Web --> Postgres
    Reservas --> Postgres
    Operacion --> Postgres
    Pagos --> Postgres
    Usuarios --> Postgres
    Integraciones --> Redis
    CeleryWorker --> Redis
    CeleryBeat --> Redis
    CeleryWorker --> Postgres
```

## Ruteo Nginx

| Ruta publica | Destino interno | Responsabilidad |
| --- | --- | --- |
| `/` | `web-bff:8000` | Panel web, i18n y BFF |
| `/static/` | volumen `static-data` | Archivos estaticos recolectados por Django |
| `/health` | Nginx | Health check del gateway |
| `/api/v1/disponibilidad` | `reservas-service:5001` | Consulta de cargadores disponibles |
| `/api/v1/reservas*` | `reservas-service:5001` | Crear, confirmar, check-in y cancelar reservas |
| `/api/v1/estaciones` | `operacion-service:5002` | Estaciones y cargadores |
| `/api/v1/sesiones*` | `operacion-service:5002` | Inicio y cierre de sesiones |
| `/api/v1/cobros` | `pagos-service:5003` | Consulta de cobros |
| `/api/v1/system-info` | `integraciones-service:5004` | Servicio JSON propio |
| `/api/v1/integraciones/*` | `integraciones-service:5004` | Aliado y API de terceros |
| `/api/v1/cuenta` | `usuarios-service:5005` | Estado de cuenta del usuario demo |

El gateway usa el DNS interno de Docker (`127.0.0.11`) para resolver servicios por nombre y evitar quedarse con IPs obsoletas si un contenedor se recrea.

## Strangler Pattern aplicado

| Bounded context | Estado Entrega 2 | Evidencia |
| --- | --- | --- |
| Reservas | Extraido a Flask para rutas de disponibilidad y ciclo de reserva | `services/reservas_service/` |
| Operacion | Extraido a Flask para estaciones y sesiones de carga | `services/operacion_service/` |
| Pagos | Extraido a Flask para cobros y cobro interno entre servicios | `services/pagos_service/` |
| Integraciones | Extraido a Flask para system-info, aliado y Open Charge Map | `services/integraciones_service/` |
| Usuarios | Extraido a Flask para estado de cuenta | `services/usuarios_service/` |
| UI/BFF | Permanece en Django como fachada web, admin y fallback local de handlers | `shared/`, `api/`, `shared/service_gateway.py` |

La base de datos sigue compartida para mantener el alcance del curso controlado, pero el ruteo y los procesos ya corren como servicios independientes. Esto permite migrar hacia database-per-service en una siguiente etapa sin romper el contrato publico. `system-info` expone `architecture.business_api_migration_percentage=100`, dejando trazable el cumplimiento del bonus.

## Comandos de despliegue

```bash
cp .env.example .env
# Ajustar en .env: DJANGO_ALLOWED_HOSTS, DJANGO_CSRF_TRUSTED_ORIGINS,
# ALLY_BASE_URL y OPEN_CHARGE_MAP_API_KEY.
docker compose up -d --build
docker compose ps
curl http://localhost/health
curl http://localhost/api/v1/system-info
curl http://localhost/api/v1/cuenta
./scripts/verify_entrega2.sh http://localhost
```

En EC2 se usa el mismo flujo, sustituyendo `localhost` por la IP elastica asignada por AWS Academy.

Para la sustentacion con integraciones reales:

```bash
STRICT_EXTERNALS=1 ./scripts/verify_entrega2.sh http://<IP_ELASTICA>
docker compose exec -T celery-worker celery -A cargaya inspect ping
```

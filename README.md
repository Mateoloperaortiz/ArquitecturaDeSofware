# CargaYA - Arquitectura Hibrida Django + Flask + Nginx

Plataforma de reservas de cargadores para vehiculos electricos (EV). La Entrega 2 evoluciona el monolito Django/DRF hacia un ecosistema hibrido con microservicios Flask, API Gateway Nginx, Postgres, Redis/Celery, adapters para integraciones externas e i18n con gettext. Django queda como BFF/UI/admin; las APIs publicas de negocio se sirven por microservicios Flask para sustentar el bono de excelencia arquitectonica.

## Requisitos

- Docker y Docker Compose
- Python 3.14.4 para ejecucion local sin contenedores
- Instancia EC2 en AWS Academy para sustentacion

## Ejecucion con Docker Compose

```bash
cp .env.example .env
docker compose up -d --build
curl http://localhost/health
curl http://localhost/api/v1/system-info
./scripts/verify_entrega2.sh http://localhost
```

El punto unico de entrada es Nginx en `http://localhost` o en la IP elastica de EC2. Los servicios internos no publican puertos al host.

## Arquitectura de Entrega 2

| Componente | Tecnologia | Responsabilidad |
| --- | --- | --- |
| `nginx` | Nginx | API Gateway y ruteo por prefijo |
| `web-bff` | Django + DRF + Gunicorn | UI, BFF y rutas que permanecen en el monolito |
| `reservas-service` | Flask + Gunicorn | Disponibilidad y ciclo de reservas |
| `operacion-service` | Flask + Gunicorn | Estaciones, cargadores y sesiones |
| `pagos-service` | Flask + Gunicorn | Cobros internos y consulta de cobros |
| `integraciones-service` | Flask + Gunicorn | JSON del sistema, aliado y Open Charge Map |
| `usuarios-service` | Flask + Gunicorn | Estado de cuenta del usuario demo |
| `postgres` | PostgreSQL 16 | Base de datos del ecosistema |
| `redis` | Redis 7 | Broker/cache |
| `celery-worker` / `celery-beat` | Celery | Eventos, no-show, cache warming y reportes |

## Ejecucion local sin contenedores

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_data
python manage.py test
python manage.py runserver
```

## Panel web

Al acceder a `http://localhost:8000/` se carga un panel web interactivo (wizard de 5 pasos) que permite recorrer el flujo completo de reserva, check-in, sesion de carga y cobro. Incluye mapa de estaciones (Leaflet), estimacion de costos en tiempo real y un historial de cobros.

## Endpoints principales

| Metodo | Ruta | Descripcion |
|--------|------|-------------|
| `GET`  | `/api/v1/disponibilidad` | Cargadores disponibles por franja horaria |
| `POST` | `/api/v1/reservas` | Crear reserva |
| `POST` | `/api/v1/reservas/{id}/confirmar` | Confirmar reserva |
| `POST` | `/api/v1/reservas/{id}/check-in` | Registrar check-in con token |
| `POST` | `/api/v1/reservas/{id}/cancelar` | Cancelar reserva |
| `POST` | `/api/v1/sesiones/iniciar` | Iniciar sesion de carga |
| `POST` | `/api/v1/sesiones/{id}/finalizar` | Finalizar sesion y generar cobros |
| `GET`  | `/api/v1/cobros` | Listar cobros |
| `GET`  | `/api/v1/cuenta` | Estado de cuenta del usuario demo |
| `GET`  | `/api/v1/system-info` | Servicio JSON provisto por el equipo |
| `GET`  | `/api/v1/integraciones/aliado` | Consumo del servicio del equipo aliado |
| `GET`  | `/api/v1/integraciones/open-charge-map` | API de terceros via Adapter |

## Bono de Excelencia Arquitectonica

El bonus se sustenta con una migracion completa de las APIs publicas de negocio a microservicios Flask detras de Nginx:

- `reservas-service`: disponibilidad y ciclo de reserva.
- `operacion-service`: estaciones y sesiones.
- `pagos-service`: cobros.
- `integraciones-service`: system-info, aliado y Open Charge Map.
- `usuarios-service`: estado de cuenta.

`GET /api/v1/system-info` expone la seccion `architecture`, donde se evidencia `business_api_migration_percentage=100` y `django_role=web-bff-ui-admin`.

## Comandos de gestion

```bash
# Procesar reservas vencidas y aplicar penalidad no-show
python manage.py procesar_no_show

# Crear/actualizar datos demo (10 estaciones Medellín con 26 cargadores)
python manage.py seed_demo_data
```

## Variables de entorno configurables

| Variable | Default | Descripcion |
|----------|---------|-------------|
| `TARIFA_KWH` | `1200` | Tarifa por kWh en pesos |
| `TARIFA_IDLE_POR_MINUTO` | `250` | Tarifa por minuto de idle fee |
| `PENALIDAD_NO_SHOW` | `12000` | Monto de penalidad por no-show |
| `RESERVA_GRACIA_MINUTOS` | `10` | Minutos de gracia antes de no-show |
| `IDLE_TOLERANCIA_MINUTOS` | `5` | Minutos de tolerancia antes de idle fee |
| `UMBRAL_BLOQUEO_NO_SHOW` | `3` | Strikes para bloquear cuenta |
| `PAYMENT_BACKEND` | `MOCK` | Pasarela de pago (`MOCK` o `REAL`) |
| `USUARIOS_SERVICE_URL` | `http://usuarios-service:5005` | URL interna del microservicio de usuarios |
| `ALLY_BASE_URL` | vacio | URL JSON del equipo aliado para sustentacion |
| `OPEN_CHARGE_MAP_API_KEY` | vacio | API key usada por el adapter de Open Charge Map |

En AWS configure `DJANGO_ALLOWED_HOSTS` con la IP elastica o dominio y agregue el origen a `DJANGO_CSRF_TRUSTED_ORIGINS`, por ejemplo `http://<IP_ELASTICA>`.

Para comprobar una sustentacion con integraciones reales:

```bash
STRICT_EXTERNALS=1 ./scripts/verify_entrega2.sh http://<IP_ELASTICA>
docker compose exec -T celery-worker celery -A cargaya inspect ping
```

`ALLY_BASE_URL`, `OPEN_CHARGE_MAP_API_KEY` y `.env` no se versionan para evitar publicar secretos.

## Correcciones E1 atendidas

Las correcciones notificadas en la Entrega 1 se consideran cerradas antes de esta version. La evidencia queda trazada en la wiki tecnica, pruebas automatizadas, diagramas actualizados, documentacion de decisiones y flujo end-to-end reproducible con `seed_demo_data`.

## Documentacion para Wiki

- Local: `docs/wiki/`
- GitHub Wiki: https://github.com/Mateoloperaortiz/ArquitecturaDeSofware/wiki

## Publicacion automatizada de Wiki

La wiki se publica automaticamente via GitHub Actions. Cada push a `main` que incluya cambios en `docs/wiki/**` dispara el workflow `.github/workflows/publish-wiki.yml`, que sincroniza los archivos hacia la GitHub Wiki sin necesidad de correr nada manualmente.

Para previsualizar cambios localmente antes de hacer push, existe el script manual:

```bash
# Previsualiza cambios (sin push)
./scripts/publish_wiki.sh --dry-run

# Publica manualmente (alternativa al workflow)
./scripts/publish_wiki.sh
```

Opciones utiles del script:

- `--message "docs(wiki): ..."` para personalizar el commit.
- `--repo OWNER/REPO` para forzar el repositorio destino.
- `--delete-missing` para sync estricto (elimina `.md` remotos no presentes en `docs/wiki`).

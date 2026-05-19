# Pruebas y Evidencias

> Navegacion: [[Home]] | [[Decisiones-Arquitectura]] | [[Patrones-Usados]] | [[Diagrama-Clases]] | [[Diagrama-Secuencia]] | [[API-Gateway]]

## Que queriamos validar

Nos propusimos verificar que el flujo principal de negocio cumpliera las invariantes de dominio, las transiciones de estado, la generacion de cobros, los contratos de microservicios y las integraciones con adapters. En total implementamos 23 tests que cubren desde la creacion de reservas hasta el flujo completo de una sesion de carga.

## Suites implementadas

| Suite | Tipo | Que cubre |
| --- | --- | --- |
| `tests/test_reserva_builder.py` | Unitaria | Creacion valida y rechazo de solapamiento |
| `tests/test_no_show.py` | Integracion dominio + comando | No-show, strike al usuario y cobro de penalidad |
| `tests/test_sesion_carga.py` | Integracion de servicios | Cobro de energia + idle al finalizar sesion |
| `tests/test_api_flujo.py` | API end-to-end | Flujo disponibilidad -> reserva -> check-in -> sesion + validaciones HTTP 400/404/409 |
| `tests/test_payment_factory.py` | Unitaria | Seleccion de pasarela por `PAYMENT_BACKEND` (prefijo `mock-` vs `real-`) |
| `tests/test_seed_demo_data.py` | Integracion de comando | Seed idempotente para datos demo (10 estaciones, 26 cargadores) |
| `tests/test_microservice_contracts.py` | Contratos Entrega 2 | System-info, estaciones, cuenta, aliado, Open Charge Map, adapters inyectados y tarea de reporte |

## Cobertura funcional

- Reserva valida y bloqueo de franjas solapadas.
- Validacion de horario de estacion via `estacion_esta_abierta()`.
- Validacion de compatibilidad de conector vehiculo/cargador.
- Procesamiento de no-show con cambio de estado y penalidad.
- Facturacion de energia e idle fee en cierre de sesion.
- Flujo transaccional completo via endpoints DRF.
- Errores semanticos de negocio expuestos como `400` (rango de disponibilidad y `liberado_en` invalido).
- Prueba de estrategia de pasarela (`MOCK`/`REAL`) por prefijo de transaccion.
- Provision reproducible de datos demo para sustentacion.
- Contratos JSON expuestos por microservicios Flask.
- Estado de cuenta expuesto por `usuarios-service`.
- Evidencia del bono en `system-info.architecture`.
- Consumo de aliado con adapter inyectable.
- Normalizacion de Open Charge Map via Adapter.
- Smoke test de Celery para reporte operativo.

## Comandos de reproduccion

```bash
# Ejecutar todas las pruebas
python manage.py test

# Ejecutar prueba especifica
python manage.py test tests.test_reserva_builder
python manage.py test tests.test_no_show
python manage.py test tests.test_sesion_carga
python manage.py test tests.test_api_flujo
python manage.py test tests.test_seed_demo_data
python manage.py test tests.test_microservice_contracts

# Verificar stack local/EC2 por HTTP
./scripts/verify_entrega2.sh http://localhost
STRICT_EXTERNALS=1 ./scripts/verify_entrega2.sh http://<IP_ELASTICA>

# Prueba de pasarela con backend especifico
PAYMENT_BACKEND=MOCK python manage.py test tests.test_payment_factory
PAYMENT_BACKEND=REAL python manage.py test tests.test_payment_factory

# Comandos de gestion
python manage.py procesar_no_show
python manage.py seed_demo_data
```

## Verificacion ejecutada (2026-05-14)

Corrimos los checks locales en este repositorio y todos pasaron:

- `./.venv/bin/python manage.py check`
  - `System check identified no issues (0 silenced).`
- `./.venv/bin/python manage.py test`
  - `Found 23 test(s)`
  - `Ran 23 tests`
  - `OK`
  - Salida observada durante pruebas: `Reservas no-show procesadas: 1`
- `docker compose config --quiet`
  - Compose valido para Postgres, Redis, Django, Flask, Celery, Nginx y `usuarios-service`.
- `docker compose --dry-run build`
  - Build plan valido para `web-bff`, `reservas-service`, `operacion-service`, `pagos-service`, `integraciones-service`, `usuarios-service`, `celery-worker` y `celery-beat`.
- `./.venv/bin/python manage.py seed_demo_data`
  - `Datos demo listos.`
  - `usuario_id=... username=demo_cargaya`
  - `Estaciones Medellín: 10`
  - `Cargadores totales: 26`

### Verificacion final en Docker/EC2

Cuando Docker este activo o la instancia EC2 este lista, estos comandos cierran la evidencia de sustentacion:

- `docker compose up -d --build`
  - Deben quedar saludables `web-bff`, `reservas-service`, `operacion-service`, `pagos-service`, `integraciones-service`, `usuarios-service`, `postgres`, `redis` y `nginx`.
- `curl http://<BASE_URL>/api/v1/system-info`
  - Debe responder `200 OK` con `usuarios-service`, target `aws-academy-ec2` y `business_api_migration_percentage=100`.
- `curl http://<BASE_URL>/api/v1/cuenta`
  - Debe responder `200 OK` con `id`, `username`, `estado_cuenta` y `strikes_no_show`.
- `./scripts/verify_entrega2.sh http://<BASE_URL>`
  - Valida health, system-info, cuenta e integraciones con fallback resiliente.
- `STRICT_EXTERNALS=1 ./scripts/verify_entrega2.sh http://<IP_ELASTICA>`
  - Valida la sustentacion AWS con aliado y Open Charge Map reales.
- `docker compose exec -T celery-worker celery -A cargaya inspect ping`
  - Debe responder con al menos `1 node online`.

## Riesgos y mejoras que identificamos

- Agregar caso automatizado de token de check-in invalido (actualmente validado por servicio pero sin test dedicado).
- Incluir casos de borde de horario de estacion (`apertura/cierre` y cruce de medianoche).
- Agregar prueba de validacion de conector incompatible en `ReservaBuilder`.
- Medir cobertura con `coverage.py` para fijar meta minima por modulo.

## Correcciones E1 atendidas

Las correcciones de la Entrega 1 fueron cerradas antes de esta version. La evidencia usada para sustentarlo es:

- Tests automatizados verdes sobre flujo principal, no-show, pagos, contratos y datos demo.
- Diagramas actualizados de clases, secuencia y despliegue.
- Wiki tecnica sincronizable desde `docs/wiki/`.
- Script reproducible de verificacion local/EC2.
- Rama `main` como fuente de entrega.

## Publicacion de la Wiki en GitHub

La wiki se publica automaticamente via GitHub Actions. Cada vez que hacemos push a `main` y los cambios incluyen archivos en `docs/wiki/**`, el workflow `.github/workflows/publish-wiki.yml` sincroniza esos archivos hacia la GitHub Wiki del repositorio sin necesidad de correr nada manualmente.

Si queremos previsualizar cambios antes de hacer push, podemos usar el script local:

```bash
# Previsualiza cambios sin publicar
./scripts/publish_wiki.sh --dry-run

# Publica manualmente (util si el workflow no esta disponible)
./scripts/publish_wiki.sh

# Sync estricto: elimina paginas remotas que ya no estan en docs/wiki/
./scripts/publish_wiki.sh --delete-missing
```

En la mayoria de los casos no necesitamos correr el script — basta con hacer commit y push a `main` con cambios en `docs/wiki/`.

## Evidencia Git Flow

- PR creado y mergeado desde `feature/pr-workflow-proof` hacia `main` el `2026-02-10`.

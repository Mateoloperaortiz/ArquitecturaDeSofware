# Pruebas y Evidencias

> Navegacion: [[Home]] | [[Decisiones-Arquitectura]] | [[Patrones-Usados]] | [[Diagrama-Clases]] | [[Diagrama-Secuencia]] | [[API-Gateway]]

## Objetivo de calidad

Validar que el flujo principal de negocio cumpla invariantes de dominio, transiciones de estado y generacion de cobros.

## Suites implementadas

| Suite | Tipo | Regla cubierta |
| --- | --- | --- |
| `tests/test_reserva_builder.py` | Unitaria | Creacion valida y rechazo de solapamiento |
| `tests/test_no_show.py` | Integracion dominio + comando | No-show, strike al usuario y cobro de penalidad |
| `tests/test_sesion_carga.py` | Integracion de servicios | Cobro de energia + idle al finalizar sesion |
| `tests/test_api_flujo.py` | API end-to-end | Flujo disponibilidad -> reserva -> check-in -> sesion + validaciones HTTP 400/404/409 |
| `tests/test_payment_factory.py` | Unitaria | Seleccion de pasarela por `PAYMENT_BACKEND` |
| `tests/test_seed_demo_data.py` | Integracion de comando | Seed idempotente para datos demo (`seed_demo_data`) |

## Cobertura funcional inicial

- Reserva valida y bloqueo de franjas solapadas.
- Procesamiento de no-show con cambio de estado y penalidad.
- Facturacion de energia e idle fee en cierre de sesion.
- Flujo transaccional completo via endpoints DRF.
- Errores semanticos de negocio expuestos como `400` (rango de disponibilidad y `liberado_en` invalido).
- Prueba de estrategia de pasarela (`MOCK`/`REAL`) por prefijo de transaccion.
- Provision reproducible de datos demo para sustentacion.

## Comandos de reproduccion

```bash
python manage.py test
python manage.py procesar_no_show
python manage.py seed_demo_data
PAYMENT_BACKEND=MOCK python manage.py test tests.test_payment_factory
PAYMENT_BACKEND=REAL python manage.py test tests.test_payment_factory
```

## Verificacion ejecutada (2026-02-12)

Comandos corridos localmente en este repositorio:

- `./.venv/bin/python manage.py check`
  - `System check identified no issues (0 silenced).`
- `./.venv/bin/python manage.py test tests.test_payment_factory`
  - `Found 2 test(s)`
  - `Ran 2 tests in 0.001s`
  - `OK`
- `./.venv/bin/python manage.py test`
  - `Found 14 test(s)`
  - `Ran 14 tests`
  - `OK`
  - Salida observada durante pruebas: `Reservas no-show procesadas: 1`
- `./.venv/bin/python manage.py seed_demo_data`
  - `Datos demo listos.`
  - `usuario_id=... username=demo_cargaya`
  - `vehiculo_id=...`
  - `estacion_id=...`
  - `cargador_id=...`

## Riesgos y mejoras sugeridas

- Agregar caso automatizado de token de check-in invalido (actualmente validado por servicio).
- Incluir casos de borde de horario de estacion (`apertura/cierre` y cruce de medianoche).
- Medir cobertura con `coverage.py` para fijar meta minima por modulo.

## Guia para publicar en GitHub Wiki

1. Ejecutar `./scripts/publish_wiki.sh --dry-run` para previsualizar cambios.
2. Ejecutar `./scripts/publish_wiki.sh` para publicar.
3. Verificar enlaces `[[...]]` desde `Home` y render de Mermaid en la Wiki remota.
4. Opcional: usar `./scripts/publish_wiki.sh --delete-missing` para sync estricto de paginas `.md`.

## Evidencia Git Flow

- PR creado y mergeado desde `feature/pr-workflow-proof` hacia `main` el `2026-02-10`.

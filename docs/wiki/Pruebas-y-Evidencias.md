# Pruebas y Evidencias

## Suites implementadas

- `tests/test_reserva_builder.py`
- `tests/test_no_show.py`
- `tests/test_sesion_carga.py`
- `tests/test_api_flujo.py`
- `tests/test_payment_factory.py`

## Cobertura funcional inicial

- Creacion de reserva valida y rechazo de solapamientos.
- Procesamiento de no-show con penalidad y strike al usuario.
- Flujo de sesion con cobro de energia e idle.
- Integracion API del flujo transaccional.
- Seleccion de pasarela por entorno (`PAYMENT_BACKEND=MOCK|REAL`) con evidencia de prefijo de transaccion.

## Comandos

```bash
python manage.py test
python manage.py procesar_no_show
PAYMENT_BACKEND=MOCK python manage.py test tests.test_payment_factory
PAYMENT_BACKEND=REAL python manage.py test tests.test_payment_factory
```

## Verificacion ejecutada (2026-02-10)

Comandos corridos en local:

- `./.venv/bin/python manage.py test tests.test_payment_factory` -> `Ran 2 tests ... OK`
- `./.venv/bin/python manage.py test` -> `Found 7 test(s) ... OK`

## Guia para publicar en GitHub Wiki

1. Crear paginas con el mismo nombre en la Wiki remota.
2. Copiar contenido desde `docs/wiki/*.md`.
3. Mantener enlaces entre paginas desde `Home`.

## Evidencia Git Flow (PR real)

- PR creado y mergeado desde `feature/pr-workflow-proof` hacia `main` el 2026-02-10.

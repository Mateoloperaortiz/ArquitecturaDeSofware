# CargaYA - Nucleo de Negocio (Django + DRF)

Implementacion base del dominio de CargaYA para reservas de cargadores EV, con service layer, builder, factory y pruebas.

## Requisitos

- Python 3.9+

## Ejecucion local

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py test
python manage.py runserver
```

## Endpoints principales

- `GET /api/v1/disponibilidad`
- `POST /api/v1/reservas`
- `POST /api/v1/reservas/{id}/confirmar`
- `POST /api/v1/reservas/{id}/check-in`
- `POST /api/v1/reservas/{id}/cancelar`
- `POST /api/v1/sesiones/iniciar`
- `POST /api/v1/sesiones/{id}/finalizar`
- `GET /api/v1/cobros`

## Comando no-show

```bash
python manage.py procesar_no_show
```

## Documentacion para Wiki

- Local: `docs/wiki/`
- GitHub Wiki: https://github.com/Mateoloperaortiz/ArquitecturaDeSofware/wiki

# CargaYA - Nucleo de Negocio (Django + DRF)

Plataforma de reservas de cargadores para vehiculos electricos (EV), con service layer, builder, factory, validacion de horarios y panel web interactivo. Desarrollada como proyecto de Arquitectura de Software, modularizada por bounded context.

## Requisitos

- Python 3.9+

## Ejecucion local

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

## Comandos de gestion

```bash
# Procesar reservas vencidas y aplicar penalidad no-show
python manage.py procesar_no_show

# Crear/actualizar datos demo (10 estaciones Medellín con 25 cargadores)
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

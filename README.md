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

## Comando de datos demo

```bash
python manage.py seed_demo_data
```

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

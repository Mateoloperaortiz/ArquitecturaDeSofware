#!/bin/sh
set -e

python /app/scripts/compile_locale.py
exec celery -A cargaya worker --loglevel=INFO

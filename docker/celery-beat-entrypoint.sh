#!/bin/sh
set -e

python /app/scripts/compile_locale.py
exec celery -A cargaya beat --loglevel=INFO

#!/bin/sh
set -e

python /app/scripts/compile_locale.py
python /app/manage.py migrate --noinput
python /app/manage.py collectstatic --noinput
python /app/manage.py seed_demo_data

exec "$@"

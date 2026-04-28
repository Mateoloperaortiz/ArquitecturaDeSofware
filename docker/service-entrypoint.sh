#!/bin/sh
set -e

python /app/scripts/compile_locale.py

exec "$@"

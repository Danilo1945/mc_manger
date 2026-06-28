#!/bin/bash
set -e

echo "→ Ejecutando migraciones..."
python manage.py migrate --noinput

echo "→ Recopilando archivos estáticos..."
python manage.py collectstatic --noinput

echo "→ Iniciando servidor..."
exec daphne -b 0.0.0.0 -p 8000 config.asgi:application

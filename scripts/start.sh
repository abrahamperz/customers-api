#!/bin/sh
set -e

# Aplica las migraciones pendientes antes de levantar la API.
alembic upgrade head

# Datos de demo (uno por estado) solo si se pide explícitamente.
if [ "${SEED_DEMO_DATA:-false}" = "true" ]; then
    python -m app.seed
fi

exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"

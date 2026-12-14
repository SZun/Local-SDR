#!/bin/sh
set -eu
if [ "${SERVICE:-gateway}" = gateway ] && [ -n "${DATABASE_URL:-}" ]; then
  alembic upgrade head
  python -m services.store
fi
exec uvicorn "services.${SERVICE:-gateway}.app:app" --host 0.0.0.0 --port "${PORT:-8000}" --no-access-log

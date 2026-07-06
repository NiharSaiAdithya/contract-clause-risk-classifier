#!/bin/sh
set -e

# db's healthcheck (in docker-compose.yml) already gates container startup order, but Postgres
# accepting TCP connections doesn't always mean it's fully ready for DDL immediately -- retry
# migrations a few times before giving up, rather than crash-looping on a slow first boot.
attempt=0
until alembic upgrade head; do
  attempt=$((attempt + 1))
  if [ "$attempt" -ge 10 ]; then
    echo "alembic upgrade head failed after 10 attempts, giving up"
    exit 1
  fi
  echo "alembic upgrade head failed, retrying in 3s (attempt $attempt/10)..."
  sleep 3
done

exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

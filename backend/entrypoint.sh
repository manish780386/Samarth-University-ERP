#!/bin/sh
set -e
if [ "$RUN_MIGRATIONS" = "1" ]; then
  python manage.py migrate --noinput
  python manage.py collectstatic --noinput
  if [ "$SEED_DEMO" = "1" ]; then python manage.py seed_demo; fi
fi
exec "$@"

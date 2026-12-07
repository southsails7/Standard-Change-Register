#!/bin/sh
# Container start-up: prepare the database, then hand over to Gunicorn.
#
# Render's free tier has an ephemeral filesystem, so the SQLite database is
# recreated on every start. Running migrations and the seed here keeps the
# demo usable after each restart.
set -eu

echo "Starting Standard Change Register (version ${APP_VERSION:-dev})"

echo "Applying database migrations"
alembic upgrade head

echo "Seeding demo data (skipped if the database already has data)"
python seed.py

# exec replaces the shell so Gunicorn receives stop signals directly.
exec gunicorn --config gunicorn.conf.py wsgi:app

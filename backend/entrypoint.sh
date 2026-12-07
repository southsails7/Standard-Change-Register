#!/bin/sh
# Container start-up: prepare the database, then hand over to Gunicorn.
#
# Render's free tier has an ephemeral filesystem, so the SQLite database is
# recreated on every start. Running migrations and the seed here keeps the
# demo usable after each restart.
set -eu

echo "Starting Standard Change Register (version ${APP_VERSION:-dev})"

# Phase 2 adds these two steps:
#   alembic upgrade head
#   python seed.py        (only inserts demo data when the database is empty)

# exec replaces the shell so Gunicorn receives stop signals directly.
exec gunicorn --config gunicorn.conf.py wsgi:app

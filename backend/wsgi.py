"""WSGI entry point used by Gunicorn (``gunicorn wsgi:app``) and ``flask run``."""

from app import create_app

app = create_app()

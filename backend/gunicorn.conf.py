"""Gunicorn settings for the container (Render sets ``PORT``)."""

import os

bind = f"0.0.0.0:{os.environ.get('PORT', '10000')}"
# Two workers with threads suit Render's small free instance. SQLite handles
# this level of concurrency for a proof of concept.
workers = int(os.environ.get("WEB_CONCURRENCY", "2"))
threads = int(os.environ.get("GUNICORN_THREADS", "4"))
timeout = 60
# Access and error logs go to stdout/stderr so Render collects them.
accesslog = "-"
errorlog = "-"

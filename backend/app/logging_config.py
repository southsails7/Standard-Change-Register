"""Logging configuration: the one place where log handlers are set up.

Every record goes to stdout (Render collects it) and, outside tests, to a
rotating file at ``logs/app.log`` (5 MB, 3 backups). Each line includes the
timestamp, level, logger name, request ID and user ID.
"""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from flask import Flask, g, has_request_context

LOG_FORMAT = (
    "%(asctime)s %(levelname)s [%(name)s] "
    "request_id=%(request_id)s user_id=%(user_id)s %(message)s"
)
LOG_FILE_NAME = "app.log"
LOG_FILE_MAX_BYTES = 5 * 1024 * 1024
LOG_FILE_BACKUPS = 3

#: Placeholder written when a value is unknown (no request, or anonymous user).
UNKNOWN = "-"


class RequestContextFilter(logging.Filter):
    """Add ``request_id`` and ``user_id`` to every log record.

    The values are read from ``flask.g``, where the request middleware stores
    them. Outside a request both are shown as ``-``.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        """Attach the context fields and always keep the record."""
        if has_request_context():
            record.request_id = g.get("request_id", UNKNOWN)
            record.user_id = g.get("user_id", UNKNOWN)
        else:
            record.request_id = UNKNOWN
            record.user_id = UNKNOWN
        return True


def configure_logging(app: Flask) -> None:
    """Attach stdout and (optionally) rotating file handlers to the root logger.

    Handlers are replaced rather than added, so calling ``create_app`` several
    times (as the tests do) never produces duplicate log lines.
    """
    formatter = logging.Formatter(LOG_FORMAT)
    context_filter = RequestContextFilter()
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    if app.config["LOG_TO_FILE"]:
        handlers.append(_build_file_handler(Path(app.config["LOG_DIR"])))

    root = logging.getLogger()
    for existing in list(root.handlers):
        root.removeHandler(existing)
    for handler in handlers:
        handler.setFormatter(formatter)
        handler.addFilter(context_filter)
        root.addHandler(handler)
    root.setLevel(app.config["LOG_LEVEL"])

    # Flask's own logger should use the root handlers, not its default one.
    app.logger.handlers.clear()
    app.logger.propagate = True


def _build_file_handler(log_dir: Path) -> RotatingFileHandler:
    """Create the rotating file handler, making the log folder if needed."""
    log_dir.mkdir(parents=True, exist_ok=True)
    return RotatingFileHandler(
        log_dir / LOG_FILE_NAME,
        maxBytes=LOG_FILE_MAX_BYTES,
        backupCount=LOG_FILE_BACKUPS,
        encoding="utf-8",
    )

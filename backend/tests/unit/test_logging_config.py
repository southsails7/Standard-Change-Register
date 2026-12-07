"""Unit tests for the logging configuration."""

import logging
from logging.handlers import RotatingFileHandler

from app import create_app
from app.config import TestingConfig
from app.logging_config import (
    LOG_FILE_BACKUPS,
    LOG_FILE_MAX_BYTES,
    RequestContextFilter,
)


def test_filter_uses_placeholders_outside_a_request() -> None:
    record = logging.LogRecord("x", logging.INFO, __file__, 1, "msg", None, None)

    RequestContextFilter().filter(record)

    assert record.request_id == "-"
    assert record.user_id == "-"


def test_filter_reads_request_id_inside_a_request(app) -> None:
    record = logging.LogRecord("x", logging.INFO, __file__, 1, "msg", None, None)

    with app.test_request_context("/"):
        from flask import g

        g.request_id = "abc"
        RequestContextFilter().filter(record)

    assert record.request_id == "abc"
    assert record.user_id == "-"


def test_file_handler_rotates_at_5mb_with_3_backups(tmp_path) -> None:
    create_app(
        TestingConfig,
        overrides={"LOG_TO_FILE": True, "LOG_DIR": tmp_path / "logs"},
    )

    handlers = [
        h for h in logging.getLogger().handlers if isinstance(h, RotatingFileHandler)
    ]
    assert len(handlers) == 1
    assert handlers[0].maxBytes == LOG_FILE_MAX_BYTES == 5 * 1024 * 1024
    assert handlers[0].backupCount == LOG_FILE_BACKUPS == 3
    assert (tmp_path / "logs" / "app.log").exists()
    handlers[0].close()


def test_repeated_app_creation_does_not_duplicate_handlers() -> None:
    create_app(TestingConfig)
    create_app(TestingConfig)

    assert len(logging.getLogger().handlers) == 1

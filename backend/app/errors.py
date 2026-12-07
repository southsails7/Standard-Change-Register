"""The JSON error envelope and the handlers that produce it.

Every API error has the same shape::

    {"error": {"code": "NOT_FOUND", "message": "...", "fields": {...}}}

``fields`` is only present for validation errors. Services raise the domain
exceptions in ``app/exceptions.py``; this module maps each one to an HTTP
status, so no route needs its own ``try``/``except``.
"""

from __future__ import annotations

import logging
from http import HTTPStatus

from flask import Flask, Response, jsonify
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException

from app.exceptions import (
    AccountLockedError,
    AppError,
    AuthenticationError,
    BadRequestError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationFailedError,
)

logger = logging.getLogger(__name__)

#: HTTP status for each domain exception (the only place this mapping lives).
STATUS_BY_ERROR: dict[type[AppError], HTTPStatus] = {
    BadRequestError: HTTPStatus.BAD_REQUEST,
    AuthenticationError: HTTPStatus.UNAUTHORIZED,
    PermissionDeniedError: HTTPStatus.FORBIDDEN,
    NotFoundError: HTTPStatus.NOT_FOUND,
    ConflictError: HTTPStatus.CONFLICT,
    ValidationFailedError: HTTPStatus.UNPROCESSABLE_ENTITY,
    AccountLockedError: HTTPStatus.TOO_MANY_REQUESTS,
}

#: Plain-English messages for HTTP errors raised by Flask or Werkzeug itself.
_HTTP_MESSAGES: dict[int, tuple[str, str]] = {
    400: ("BAD_REQUEST", "The request could not be understood."),
    401: ("UNAUTHENTICATED", "Please sign in to continue."),
    403: ("FORBIDDEN", "You do not have permission to do that."),
    404: ("NOT_FOUND", "The requested resource was not found."),
    405: ("METHOD_NOT_ALLOWED", "That method is not allowed for this resource."),
    409: ("CONFLICT", "The request conflicts with the current state."),
    413: ("PAYLOAD_TOO_LARGE", "The request is too large."),
    415: ("UNSUPPORTED_MEDIA_TYPE", "Send the request body as JSON."),
    429: ("TOO_MANY_REQUESTS", "Too many attempts. Please try again later."),
}

_INTERNAL_ERROR_MESSAGE = "Something went wrong on our side. Please try again later."
_CSRF_MESSAGE = "Your session has expired or the form is out of date. Please try again."


def error_response(
    status: int, code: str, message: str, fields: dict[str, str] | None = None
) -> tuple[Response, int]:
    """Build the standard error envelope; the single source of its shape."""
    body: dict[str, object] = {"code": code, "message": message}
    if fields:
        body["fields"] = fields
    return jsonify({"error": body}), status


def status_for(error: AppError) -> int:
    """Return the HTTP status for a domain exception (400 if unmapped)."""
    for error_type in type(error).__mro__:
        if error_type in STATUS_BY_ERROR:
            return int(STATUS_BY_ERROR[error_type])
    return int(HTTPStatus.BAD_REQUEST)


def register_error_handlers(app: Flask) -> None:
    """Register handlers so every error is returned as the JSON envelope."""
    app.register_error_handler(AppError, handle_app_error)
    app.register_error_handler(CSRFError, handle_csrf_error)
    app.register_error_handler(HTTPException, handle_http_exception)
    app.register_error_handler(Exception, handle_unexpected_error)


def handle_app_error(error: AppError) -> tuple[Response, int]:
    """Convert a domain exception into a response, logging it as a WARNING."""
    status = status_for(error)
    logger.warning("%s (%s): %s", error.code, status, error.message)
    return error_response(status, error.code, error.message, error.fields)


def handle_csrf_error(error: CSRFError) -> tuple[Response, int]:
    """A missing or invalid CSRF token: refuse with a clear message."""
    logger.warning("CSRF check failed: %s", error.description)
    return error_response(400, "CSRF_FAILED", _CSRF_MESSAGE)


def handle_http_exception(error: HTTPException) -> tuple[Response, int]:
    """Convert a Werkzeug HTTP error (404, 405, ...) into the envelope."""
    status = error.code or 500
    code, message = _HTTP_MESSAGES.get(status, ("HTTP_ERROR", error.name))
    if status >= 500:
        logger.error("HTTP %s: %s", status, error.description)
    else:
        logger.warning("HTTP %s: %s", status, error.description)
    return error_response(status, code, message)


def handle_unexpected_error(error: Exception) -> tuple[Response, int]:
    """Log an unhandled exception with its stack trace and return a safe 500.

    The real error is never sent to the client; it is only in the logs, which
    can be found using the ``X-Request-ID`` header of the response.
    """
    logger.exception("Unhandled exception: %s", error)
    return error_response(500, "INTERNAL_ERROR", _INTERNAL_ERROR_MESSAGE)

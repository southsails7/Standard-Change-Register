"""The JSON error envelope and the handlers that produce it.

Every API error has the same shape::

    {"error": {"code": "NOT_FOUND", "message": "...", "fields": {...}}}

``fields`` is only present for validation errors. Services raise ``ApiError``
subclasses (for example ``ConflictError``) and these handlers turn them into
responses, so no route needs its own ``try``/``except``.
"""

from __future__ import annotations

import logging
from http import HTTPStatus

from flask import Flask, Response, jsonify
from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)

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


class ApiError(Exception):
    """Base class for errors that map directly to an HTTP error response."""

    status_code = HTTPStatus.BAD_REQUEST
    code = "BAD_REQUEST"

    def __init__(self, message: str, fields: dict[str, str] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.fields = fields


class NotFoundError(ApiError):
    """The resource does not exist, or the user may not see it (404)."""

    status_code = HTTPStatus.NOT_FOUND
    code = "NOT_FOUND"


class ConflictError(ApiError):
    """The action is not allowed in the resource's current state (409)."""

    status_code = HTTPStatus.CONFLICT
    code = "CONFLICT"


def error_response(
    status: int, code: str, message: str, fields: dict[str, str] | None = None
) -> tuple[Response, int]:
    """Build the standard error envelope; the single source of its shape."""
    body: dict[str, object] = {"code": code, "message": message}
    if fields:
        body["fields"] = fields
    return jsonify({"error": body}), status


def register_error_handlers(app: Flask) -> None:
    """Register handlers so every error is returned as the JSON envelope."""
    app.register_error_handler(ApiError, handle_api_error)
    app.register_error_handler(HTTPException, handle_http_exception)
    app.register_error_handler(Exception, handle_unexpected_error)


def handle_api_error(error: ApiError) -> tuple[Response, int]:
    """Convert an ``ApiError`` raised by a service into a response."""
    logger.warning("%s: %s", error.code, error.message)
    return error_response(
        int(error.status_code), error.code, error.message, error.fields
    )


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

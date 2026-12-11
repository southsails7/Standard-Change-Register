"""Per-request cross-cutting behaviour: request IDs and security headers."""

from __future__ import annotations

import uuid

from flask import Flask, Response, g
from flask_login import current_user

REQUEST_ID_HEADER = "X-Request-ID"

#: Content-Security-Policy for the SPA. Everything is same-origin; MUI (via
#: Emotion) injects <style> tags at runtime, so inline styles are allowed, but
#: inline and third-party scripts are not.
CONTENT_SECURITY_POLICY = "; ".join(
    [
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data:",
        "font-src 'self' data:",
        "connect-src 'self'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",
    ]
)

SECURITY_HEADERS = {
    "Content-Security-Policy": CONTENT_SECURITY_POLICY,
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "DENY",
}


def register_middleware(app: Flask) -> None:
    """Register the request ID, user ID and security header hooks on ``app``."""
    app.before_request(assign_request_id)
    app.before_request(remember_user_id)
    app.after_request(add_response_headers)


def remember_user_id() -> None:
    """Store the signed-in user's ID on ``flask.g`` so log lines include it."""
    if current_user.is_authenticated:
        g.user_id = current_user.get_id()


def assign_request_id() -> None:
    """Always generated here, never taken from the client, so log lines
    cannot be forged to look like another request's."""
    g.request_id = uuid.uuid4().hex


def add_response_headers(response: Response) -> Response:
    """Return the request ID and add the security headers to every response."""
    response.headers[REQUEST_ID_HEADER] = g.get("request_id", "")
    for name, value in SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)
    return response

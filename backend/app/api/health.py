"""Health check endpoint, used by Docker, Render and the CD smoke test."""

from __future__ import annotations

from flask import Blueprint, Response, jsonify

from app.container import get_services

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health() -> tuple[Response, int]:
    """Return 200 if the app and database are working, otherwise 503."""
    result = get_services().health.check()
    body = {
        "status": result.status,
        "database": result.database,
        "version": result.version,
    }
    return jsonify(body), 200 if result.healthy else 503

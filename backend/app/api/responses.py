"""Helper for returning response schemas as JSON."""

from __future__ import annotations

from flask import Response, jsonify
from pydantic import BaseModel


def json_response(body: BaseModel, status: int = 200) -> tuple[Response, int]:
    """Serialise a response schema to JSON (dates become ISO 8601 strings)."""
    return jsonify(body.model_dump(mode="json")), status

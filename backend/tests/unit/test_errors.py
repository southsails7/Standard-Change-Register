"""Unit tests for the error envelope and domain-exception mapping."""

import pytest
from flask import Flask

from app.errors import error_response, status_for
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


def test_error_response_omits_fields_when_empty(app: Flask) -> None:
    with app.app_context():
        response, status = error_response(404, "NOT_FOUND", "Missing")

    assert status == 404
    assert response.get_json() == {"error": {"code": "NOT_FOUND", "message": "Missing"}}


def test_error_response_includes_fields(app: Flask) -> None:
    with app.app_context():
        response, status = error_response(
            422, "VALIDATION_ERROR", "Check the form", {"title": "Too short"}
        )

    assert status == 422
    assert response.get_json()["error"]["fields"] == {"title": "Too short"}


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (BadRequestError("x"), 400),
        (AuthenticationError("x"), 401),
        (PermissionDeniedError("x"), 403),
        (NotFoundError("x"), 404),
        (ConflictError("x"), 409),
        (ValidationFailedError("x"), 422),
        (AccountLockedError("x"), 429),
        (AppError("x"), 400),
    ],
)
def test_each_domain_error_maps_to_its_status(error: AppError, status: int) -> None:
    assert status_for(error) == status


def test_domain_errors_become_envelopes(app: Flask) -> None:
    @app.get("/conflict")
    def conflict() -> str:
        raise ConflictError("Only drafts can be edited")

    @app.get("/invalid")
    def invalid() -> str:
        raise ValidationFailedError("Check the form", fields={"title": "Too short"})

    client = app.test_client()
    conflict_response = client.get("/conflict")
    invalid_response = client.get("/invalid")

    assert conflict_response.status_code == 409
    assert conflict_response.get_json()["error"] == {
        "code": "CONFLICT",
        "message": "Only drafts can be edited",
    }
    assert invalid_response.status_code == 422
    assert invalid_response.get_json()["error"]["fields"] == {"title": "Too short"}

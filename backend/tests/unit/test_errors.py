"""Unit tests for the error envelope and ``ApiError`` handling."""

from flask import Flask

from app.errors import ConflictError, NotFoundError, error_response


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


def test_api_errors_become_envelopes(app: Flask) -> None:
    @app.get("/conflict")
    def conflict() -> str:
        raise ConflictError("Only drafts can be edited")

    @app.get("/missing")
    def missing() -> str:
        raise NotFoundError("Change request not found")

    client = app.test_client()
    conflict_response = client.get("/conflict")
    missing_response = client.get("/missing")

    assert conflict_response.status_code == 409
    assert conflict_response.get_json()["error"] == {
        "code": "CONFLICT",
        "message": "Only drafts can be edited",
    }
    assert missing_response.status_code == 404
    assert missing_response.get_json()["error"]["code"] == "NOT_FOUND"

"""Integration tests for SPA serving, the error envelope and response headers."""

import pytest
from flask import Flask
from flask.testing import FlaskClient


def test_root_serves_index(client: FlaskClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert b"SPA" in response.data
    assert response.headers["Cache-Control"] == "no-cache"


def test_static_asset_is_served(client: FlaskClient) -> None:
    response = client.get("/assets/app.js")

    assert response.status_code == 200
    assert b"console.log" in response.data


@pytest.mark.parametrize("path", ["/assets/old-bundle.js", "/favicon.ico"])
def test_missing_static_file_returns_404_not_html(
    client: FlaskClient, path: str
) -> None:
    response = client.get(path)

    assert response.status_code == 404
    assert response.is_json


@pytest.mark.parametrize(
    "path", ["/requests", "/requests/12", "/admin/audit", "/no/such/page"]
)
def test_unknown_front_end_path_falls_back_to_index(
    client: FlaskClient, path: str
) -> None:
    response = client.get(path)

    assert response.status_code == 200
    assert b"SPA" in response.data


@pytest.mark.parametrize("path", ["/api", "/api/does-not-exist", "/api/a/b"])
def test_unknown_api_path_returns_json_404(client: FlaskClient, path: str) -> None:
    response = client.get(path)

    assert response.status_code == 404
    assert response.get_json() == {
        "error": {
            "code": "NOT_FOUND",
            "message": "The requested resource was not found.",
        }
    }


def test_wrong_method_returns_json_405(client: FlaskClient) -> None:
    response = client.post("/api/health")

    assert response.status_code == 405
    assert response.get_json()["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_missing_front_end_build_returns_404(app: Flask, tmp_path) -> None:
    app.config["STATIC_DIR"] = tmp_path / "empty"

    response = app.test_client().get("/requests")

    assert response.status_code == 404


def test_unexpected_error_returns_safe_500(app: Flask, caplog) -> None:
    @app.get("/boom")
    def boom() -> str:
        raise ValueError("secret internal detail")

    response = app.test_client().get("/boom")

    assert response.status_code == 500
    body = response.get_json()
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert "secret internal detail" not in response.get_data(as_text=True)
    assert "Unhandled exception" in caplog.text


def test_request_id_and_security_headers(client: FlaskClient) -> None:
    response = client.get("/api/health")

    assert len(response.headers["X-Request-ID"]) == 32
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]


def test_each_request_gets_a_new_id(client: FlaskClient) -> None:
    first = client.get("/api/health").headers["X-Request-ID"]
    second = client.get("/api/health").headers["X-Request-ID"]

    assert first != second

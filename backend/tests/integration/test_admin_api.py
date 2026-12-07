"""Integration tests for admin management of products and the catalogue
(US7, rules 8 and 9) through the real stack."""

from __future__ import annotations

import json

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog
from tests.helpers import ADMIN, ENGINEER, REVIEWER, ApiClient

PRODUCTS = "/api/admin/products"
CATALOGUE = "/api/admin/standard-changes"


def last_audit(session: Session) -> tuple[str, dict]:
    row = session.scalars(select(AuditLog).order_by(AuditLog.id.desc())).first()
    return row.action, json.loads(row.details or "{}")


# --- roles -------------------------------------------------------------------
@pytest.mark.parametrize("account", [ENGINEER, REVIEWER])
@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", PRODUCTS),
        ("post", PRODUCTS),
        ("patch", f"{PRODUCTS}/1"),
        ("get", CATALOGUE),
        ("post", CATALOGUE),
        ("patch", f"{CATALOGUE}/1"),
    ],
)
def test_only_admins_manage_the_catalogue(
    api: ApiClient, account, method: str, path: str
) -> None:
    api.login(account)

    kwargs = {} if method == "get" else {"json": {"name": "Anything"}}
    assert getattr(api, method)(path, **kwargs).status_code == 403


def test_admin_routes_require_sign_in(api: ApiClient) -> None:
    assert api.get(PRODUCTS).status_code == 401


def test_there_is_no_delete(api: ApiClient) -> None:
    api.login(ADMIN)

    response = api.client.delete(f"{PRODUCTS}/1")

    assert response.status_code == 405


# --- products ----------------------------------------------------------------
def test_admin_lists_every_product_including_inactive(
    api: ApiClient,
) -> None:
    api.login(ADMIN)
    api.patch(f"{PRODUCTS}/2", {"is_active": False})

    items = api.get(PRODUCTS).get_json()["items"]

    assert [(i["name"], i["is_active"]) for i in items] == [
        ("Case Portal", True),
        ("Citizen Notifications", True),
        ("Platform", False),
    ]


def test_admin_creates_a_product(api: ApiClient, session: Session) -> None:
    api.login(ADMIN)

    response = api.post(PRODUCTS, {"name": "  Payments  ", "description": "Cards."})

    assert response.status_code == 201
    data = response.get_json()
    assert data["name"] == "Payments" and data["is_active"] is True
    assert last_audit(session) == ("PRODUCT_CREATED", {"product": "Payments"})
    api.login(ENGINEER)
    assert "Payments" in [
        p["name"] for p in api.get("/api/products").get_json()["items"]
    ]


def test_duplicate_product_name_is_409(api: ApiClient) -> None:
    api.login(ADMIN)

    response = api.post(PRODUCTS, {"name": "case portal"})

    assert response.status_code == 409
    assert response.get_json()["error"]["message"] == (
        "A product called Case Portal already exists."
    )


def test_product_validation_is_422(api: ApiClient) -> None:
    api.login(ADMIN)

    response = api.post(PRODUCTS, {"name": "X", "description": "y" * 501})

    assert response.status_code == 422
    assert response.get_json()["error"]["fields"] == {
        "name": "Name must be at least 2 characters",
        "description": "Description must be 500 characters or fewer",
    }


def test_deactivated_product_cannot_receive_new_requests(
    api: ApiClient, session: Session
) -> None:
    api.login(ADMIN)
    response = api.patch(f"{PRODUCTS}/1", {"is_active": False})
    assert response.get_json()["is_active"] is False
    assert last_audit(session) == ("PRODUCT_DEACTIVATED", {"product": "Case Portal"})
    api.login(ENGINEER)

    names = [p["name"] for p in api.get("/api/products").get_json()["items"]]
    create = api.post(
        "/api/change-requests",
        {
            "product_id": 1,
            "title": "Add reset button",
            "description": "Adds a reset button.",
            "planned_date": "2099-01-01",
            "standard_change_id": None,
        },
    )

    assert "Case Portal" not in names
    assert create.status_code == 422
    assert "product_id" in create.get_json()["error"]["fields"]


def test_unknown_product_is_404(api: ApiClient) -> None:
    api.login(ADMIN)

    assert api.patch(f"{PRODUCTS}/999", {"name": "Anything"}).status_code == 404


# --- standard changes --------------------------------------------------------
def test_admin_creates_an_entry_with_the_next_code(
    api: ApiClient, session: Session
) -> None:
    api.login(ADMIN)

    response = api.post(
        CATALOGUE,
        {"title": "Log level change", "description": "Raise or lower a log level."},
    )

    assert response.status_code == 201
    assert response.get_json()["code"] == "SC-008"
    assert last_audit(session) == (
        "SC_CREATED",
        {"code": "SC-008", "title": "Log level change"},
    )


def test_a_client_cannot_choose_the_code(api: ApiClient) -> None:
    api.login(ADMIN)

    response = api.post(
        CATALOGUE,
        {"code": "SC-001", "title": "Log level change", "description": "Raise it."},
    )

    assert response.status_code == 422
    assert response.get_json()["error"]["fields"]["code"] == (
        "Code is not a recognised field"
    )


def test_deactivated_entry_is_no_longer_offered_or_matched(
    api: ApiClient, session: Session
) -> None:
    api.login(ADMIN)
    api.patch(f"{CATALOGUE}/4", {"is_active": False})
    assert last_audit(session) == ("SC_DEACTIVATED", {"code": "SC-004"})
    api.login(ENGINEER)

    codes = [s["code"] for s in api.get("/api/standard-changes").get_json()["items"]]

    assert "SC-004" not in codes
    # A draft that chose SC-004 earlier now goes to review when submitted.
    draft = api.post(
        "/api/change-requests",
        {
            "product_id": 1,
            "title": "Add reset button",
            "description": "Adds a reset button.",
            "planned_date": "2099-01-01",
            "standard_change_id": 1,
        },
    ).get_json()
    api.login(ADMIN)
    api.patch(f"{CATALOGUE}/1", {"is_active": False})
    api.login(ENGINEER)
    submitted = api.post(f"/api/change-requests/{draft['id']}/submit").get_json()
    assert submitted["status"] == "pending_review"


def test_edit_and_reactivate_an_entry(api: ApiClient, session: Session) -> None:
    api.login(ADMIN)

    edited = api.patch(f"{CATALOGUE}/1", {"title": "Static content change"})
    reactivated = api.patch(f"{CATALOGUE}/7", {"is_active": True})

    assert edited.get_json()["title"] == "Static content change"
    assert reactivated.get_json()["is_active"] is True
    assert last_audit(session) == ("SC_REACTIVATED", {"code": "SC-007"})


def test_empty_patch_is_422(api: ApiClient) -> None:
    api.login(ADMIN)

    response = api.patch(f"{CATALOGUE}/1", {})

    assert response.status_code == 422


def test_admin_lists_every_entry_including_inactive(api: ApiClient) -> None:
    api.login(ADMIN)

    items = api.get(CATALOGUE).get_json()["items"]

    assert [i["code"] for i in items] == [f"SC-{n:03d}" for n in range(1, 8)]
    assert [i["is_active"] for i in items] == [True] * 6 + [False]

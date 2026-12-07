"""Integration tests for the dropdown lists: /api/products, /api/standard-changes."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from app.models import Product
from tests.helpers import ADMIN, ENGINEER, REVIEWER, ApiClient


@pytest.mark.parametrize("path", ["/api/products", "/api/standard-changes"])
def test_lists_require_sign_in(api: ApiClient, path: str) -> None:
    assert api.get(path).status_code == 401


@pytest.mark.parametrize("account", [ENGINEER, REVIEWER, ADMIN])
def test_any_role_can_read_the_lists(api: ApiClient, account) -> None:
    api.login(account)

    assert api.get("/api/products").status_code == 200
    assert api.get("/api/standard-changes").status_code == 200


def test_products_are_active_only_and_in_name_order(
    api: ApiClient, session: Session
) -> None:
    session.get(Product, 2).is_active = False  # Platform
    session.commit()
    api.login(ENGINEER)

    names = [item["name"] for item in api.get("/api/products").get_json()["items"]]

    assert names == ["Case Portal", "Citizen Notifications"]


def test_standard_changes_are_active_only_and_in_code_order(api: ApiClient) -> None:
    api.login(ENGINEER)

    items = api.get("/api/standard-changes").get_json()["items"]

    assert [item["code"] for item in items] == [
        "SC-001",
        "SC-002",
        "SC-003",
        "SC-004",
        "SC-005",
        "SC-006",
    ]  # SC-007 is inactive
    assert set(items[0]) == {"id", "code", "title", "description"}

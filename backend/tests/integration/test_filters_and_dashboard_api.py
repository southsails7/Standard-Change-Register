"""Integration tests for change request filters (US4, US8) and the dashboard
counts, against the seeded data."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from sqlalchemy.orm import Session

from app.models import ChangeRequest
from tests.helpers import ADMIN, ENGINEER, REVIEWER, ApiClient

BASE = "/api/change-requests"


def references(api: ApiClient, query: str) -> list[str]:
    response = api.get(f"{BASE}?page_size=100&{query}")
    assert response.status_code == 200, response.get_json()
    return sorted(item["reference"] for item in response.get_json()["items"])


# --- filters -----------------------------------------------------------------
def test_search_matches_title_or_reference_ignoring_case(api: ApiClient) -> None:
    api.login(REVIEWER)

    assert references(api, "q=REPLICA") == ["CR-0005"]
    assert references(api, "q=cr-0011") == ["CR-0011"]


def test_search_treats_wildcards_literally(api: ApiClient) -> None:
    api.login(REVIEWER)

    assert references(api, "q=%25") == []  # "%" matches nothing, not everything
    assert references(api, "q=_") == []


def test_filter_by_status(api: ApiClient) -> None:
    api.login(REVIEWER)

    assert references(api, "status=pending_review") == [
        "CR-0009",
        "CR-0010",
        "CR-0011",
        "CR-0013",
    ]


def test_filter_by_product(api: ApiClient) -> None:
    api.login(REVIEWER)

    assert references(api, "product_id=3") == ["CR-0004", "CR-0006"]


def test_filter_by_planned_date_range(api: ApiClient, session: Session) -> None:
    today = date.today()
    expected = sorted(
        change.reference
        for change in session.query(ChangeRequest)
        if today <= change.planned_date <= today + timedelta(days=6)
    )
    api.login(REVIEWER)

    found = references(
        api,
        f"planned_from={today.isoformat()}&planned_to={(today + timedelta(days=6))}",
    )

    assert found == expected and found


def test_filters_combine_with_and(api: ApiClient) -> None:
    api.login(REVIEWER)

    assert references(api, "status=pending_review&product_id=1") == ["CR-0011"]
    assert references(api, "status=pending_review&q=rotate&product_id=2") == []


def test_engineers_only_ever_search_their_own(api: ApiClient) -> None:
    api.login(ENGINEER)

    # CR-0013 is Bob's, so Alice cannot find it even by reference.
    assert references(api, "q=CR-0013") == []


def test_empty_filters_are_ignored(api: ApiClient) -> None:
    api.login(REVIEWER)

    assert len(references(api, "q=&status=&product_id=")) == 13


@pytest.mark.parametrize(
    ("query", "field", "message"),
    [
        ("status=nonsense", "status", "Status is not valid"),
        ("product_id=0", "product_id", "Product is not valid"),
        ("planned_from=2026-13-01", "planned_from", "Planned from must be a real date"),
        (
            "planned_from=2026-12-10&planned_to=2026-12-01",
            "planned_to",
            "Planned to must be the same as or after planned from",
        ),
        ("q=" + "x" * 101, "q", "Search must be 100 characters or fewer"),
    ],
)
def test_invalid_filters_are_422(
    api: ApiClient, query: str, field: str, message: str
) -> None:
    api.login(REVIEWER)

    response = api.get(f"{BASE}?{query}")

    assert response.status_code == 422
    assert response.get_json()["error"]["fields"] == {field: message}


# --- dashboard counts --------------------------------------------------------
def test_dashboard_requires_sign_in(api: ApiClient) -> None:
    assert api.get("/api/dashboard/counts").status_code == 401


@pytest.mark.parametrize("account", [REVIEWER, ADMIN])
def test_reviewers_and_admins_count_every_request(api: ApiClient, account) -> None:
    api.login(account)

    data = api.get("/api/dashboard/counts").get_json()

    assert data["counts"] == {
        "draft": 1,
        "auto_approved": 2,
        "pending_review": 4,
        "approved": 2,
        "rejected": 2,
        "implemented": 2,
    }
    assert data["total"] == 13


def test_engineers_count_only_their_own(api: ApiClient) -> None:
    api.login(ENGINEER)

    data = api.get("/api/dashboard/counts").get_json()

    assert data["counts"]["pending_review"] == 3  # Bob's CR-0013 is not counted
    assert data["total"] == 12

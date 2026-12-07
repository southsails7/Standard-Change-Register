"""Integration tests for the audit log screen and CSV export (US9)."""

from __future__ import annotations

import csv
import io
from datetime import date, timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AuditLog
from tests.helpers import ADMIN, ENGINEER, REVIEWER, ApiClient

AUDIT = "/api/audit"


@pytest.mark.parametrize("path", [AUDIT, f"{AUDIT}/export.csv"])
@pytest.mark.parametrize("account", [ENGINEER, REVIEWER])
def test_only_admins_see_the_audit_log(api: ApiClient, account, path: str) -> None:
    api.login(account)

    assert api.get(path).status_code == 403


def test_audit_log_requires_sign_in(api: ApiClient) -> None:
    assert api.get(AUDIT).status_code == 401


def test_newest_first_and_paged(api: ApiClient, session: Session) -> None:
    total = session.scalar(select(func.count()).select_from(AuditLog))
    api.login(ADMIN)  # adds a LOGIN_SUCCESS row

    data = api.get(f"{AUDIT}?page_size=5").get_json()

    assert data["total"] == total + 1
    assert len(data["items"]) == 5
    assert data["items"][0]["action"] == "LOGIN_SUCCESS"
    assert data["items"][0]["user"]["name"] == "Eve W"
    times = [item["created_at"] for item in data["items"]]
    assert times == sorted(times, reverse=True)


def test_entries_show_the_request_and_parsed_details(api: ApiClient) -> None:
    api.login(ADMIN)

    item = api.get(f"{AUDIT}?action=CR_REJECTED&q=CR-0008").get_json()["items"][0]

    assert item["change_request"] == {"id": 8, "reference": "CR-0008"}
    assert item["details"]["reference"] == "CR-0008"
    assert "session policy" in item["details"]["comment"]


def test_filter_by_action(api: ApiClient) -> None:
    api.login(ADMIN)

    items = api.get(f"{AUDIT}?action=CR_APPROVED&page_size=100").get_json()["items"]

    assert items and {i["action"] for i in items} == {"CR_APPROVED"}


def test_search_matches_user_name_and_reference(api: ApiClient) -> None:
    api.login(ADMIN)

    by_user = api.get(f"{AUDIT}?q=charlie&page_size=100").get_json()["items"]
    by_ref = api.get(f"{AUDIT}?q=cr-0013&page_size=100").get_json()["items"]

    assert by_user and {i["user"]["name"] for i in by_user} == {"Charlie W"}
    assert by_ref and all(i["change_request"]["reference"] == "CR-0013" for i in by_ref)


def test_filter_by_date_range(api: ApiClient) -> None:
    today = date.today()
    api.login(ADMIN)

    recent = api.get(f"{AUDIT}?from={today.isoformat()}&page_size=100").get_json()
    old = api.get(
        f"{AUDIT}?to={(today - timedelta(days=25)).isoformat()}&page_size=100"
    ).get_json()

    # Today: at least Eve's sign-in. Over 25 days ago: the catalogue set-up.
    assert "LOGIN_SUCCESS" in {i["action"] for i in recent["items"]}
    assert {i["action"] for i in old["items"]} <= {
        "PRODUCT_CREATED",
        "SC_CREATED",
    }
    assert old["total"] > 0


def test_invalid_audit_filters_are_422(api: ApiClient) -> None:
    api.login(ADMIN)

    response = api.get(f"{AUDIT}?action=NOT_AN_ACTION&from=2026-12-10&to=2026-12-01")

    assert response.status_code == 422
    assert set(response.get_json()["error"]["fields"]) == {"action", "to"}


def test_csv_export(api: ApiClient, session: Session) -> None:
    api.login(ADMIN)

    response = api.get(f"{AUDIT}/export.csv?action=CR_REJECTED")

    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert response.headers["Content-Disposition"].startswith(
        'attachment; filename="audit-log-'
    )
    rows = list(csv.reader(io.StringIO(response.get_data(as_text=True))))
    assert rows[0] == ["time_utc", "user", "action", "change_request", "details"]
    assert [row[2] for row in rows[1:]] == ["CR_REJECTED", "CR_REJECTED"]
    last = session.scalars(select(AuditLog).order_by(AuditLog.id.desc())).first()
    assert last.action == "AUDIT_EXPORTED"


def test_there_is_no_way_to_change_the_audit_log(api: ApiClient) -> None:
    api.login(ADMIN)

    assert api.client.delete(f"{AUDIT}").status_code == 405
    assert api.patch(f"{AUDIT}", {"action": "x"}).status_code == 405

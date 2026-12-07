"""Integration tests for /api/change-requests (US2, US3, US4) through the real
stack: routes, schemas, service, repositories, SQLite and audit triggers."""

from __future__ import annotations

import json
from datetime import date, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from werkzeug.security import generate_password_hash

from app.models import AuditLog, ChangeRequest, StandardChange, User
from tests.helpers import ADMIN, ENGINEER, REVIEWER, ApiClient

BASE = "/api/change-requests"
OTHER_ENGINEER = ("dan.w@standardchangeregister.com", "test-other-engineer-pw")
NEXT_WEEK = (date.today() + timedelta(days=7)).isoformat()


def body(**overrides: object) -> dict[str, object]:
    """A valid create body: Case Portal, matching SC-004."""
    values: dict[str, object] = {
        "product_id": 1,
        "title": "Add reset button to the appeal form",
        "description": "Front-end only: adds a Reset form button.",
        "planned_date": NEXT_WEEK,
        "standard_change_id": 4,
    }
    values.update(overrides)
    return values


def by_reference(session: Session, reference: str) -> ChangeRequest:
    return session.scalars(
        select(ChangeRequest).where(ChangeRequest.reference == reference)
    ).one()


def first_with_status(session: Session, status: str) -> ChangeRequest:
    return session.scalars(
        select(ChangeRequest).where(ChangeRequest.status == status)
    ).first()


def audit_actions(session: Session, change_id: int) -> list[str]:
    rows = session.scalars(
        select(AuditLog)
        .where(AuditLog.change_request_id == change_id)
        .order_by(AuditLog.id)
    )
    return [row.action for row in rows]


def add_other_engineer(session: Session) -> int:
    """A second engineer (the seed has only one) for ownership tests."""
    user = User(
        name="Dan W",
        email=OTHER_ENGINEER[0],
        role="engineer",
        password_hash=generate_password_hash(OTHER_ENGINEER[1]),
    )
    session.add(user)
    session.commit()
    return user.id


def create(api: ApiClient, **overrides: object) -> dict[str, object]:
    response = api.post(BASE, body(**overrides))
    assert response.status_code == 201, response.get_json()
    return response.get_json()


# --- authentication and roles ---
@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", BASE),
        ("post", BASE),
        ("get", f"{BASE}/1"),
        ("patch", f"{BASE}/1"),
        ("post", f"{BASE}/1/submit"),
        ("post", f"{BASE}/1/implement"),
    ],
)
def test_every_endpoint_requires_sign_in(
    api: ApiClient, method: str, path: str
) -> None:
    response = getattr(api, method)(path)

    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "UNAUTHENTICATED"


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", BASE),
        ("patch", f"{BASE}/1"),
        ("post", f"{BASE}/1/submit"),
        ("post", f"{BASE}/1/implement"),
    ],
)
def test_admins_cannot_raise_or_progress_requests(
    api: ApiClient, method: str, path: str
) -> None:
    api.login(ADMIN)

    response = getattr(api, method)(path, body())

    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "FORBIDDEN"


# --- create (US2) ---
def test_engineer_creates_a_draft(api: ApiClient, session: Session) -> None:
    api.login(ENGINEER)

    data = create(api)

    assert data["reference"] == "CR-0014"  # the seed used CR-0001 to CR-0013
    assert data["status"] == "draft"
    assert data["risk_level"] is None
    assert data["product"] == {"id": 1, "name": "Case Portal"}
    assert data["requester"]["name"] == "Alice W"
    assert data["standard_change"]["code"] == "SC-004"
    assert data["actions"] == ["edit", "submit"]
    assert data["reviews"] == []
    assert audit_actions(session, data["id"]) == ["CR_CREATED"]


def test_create_trims_whitespace(api: ApiClient) -> None:
    api.login(ENGINEER)

    data = create(api, title="   Add reset button   ")

    assert data["title"] == "Add reset button"


def test_create_reports_every_invalid_field(api: ApiClient) -> None:
    api.login(ENGINEER)

    response = api.post(
        BASE, {"title": "Hi", "description": "short", "planned_date": "2026-02-30"}
    )

    assert response.status_code == 422
    error = response.get_json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["fields"] == {
        "product_id": "Enter product",
        "title": "Title must be at least 5 characters",
        "description": "Description must be at least 10 characters",
        "planned_date": "Planned date must be a real date",
    }


def test_create_rejects_a_past_planned_date(api: ApiClient) -> None:
    api.login(ENGINEER)
    yesterday = (date.today() - timedelta(days=2)).isoformat()

    response = api.post(BASE, body(planned_date=yesterday))

    assert response.status_code == 422
    assert response.get_json()["error"]["fields"] == {
        "planned_date": "Planned date must be today or in the future"
    }


def test_create_rejects_an_inactive_standard_change(api: ApiClient) -> None:
    api.login(ENGINEER)

    response = api.post(BASE, body(standard_change_id=7))  # SC-007 is inactive

    assert response.status_code == 422
    assert "standard_change_id" in response.get_json()["error"]["fields"]


def test_create_rejects_a_title_over_120_characters(api: ApiClient) -> None:
    api.login(ENGINEER)

    response = api.post(BASE, body(title="x" * 121))

    assert response.get_json()["error"]["fields"] == {
        "title": "Title must be 120 characters or fewer"
    }


def test_create_rejects_unknown_fields(api: ApiClient) -> None:
    api.login(ENGINEER)

    response = api.post(BASE, body(status="approved"))

    assert response.status_code == 422
    assert response.get_json()["error"]["fields"] == {
        "status": "Status is not a recognised field"
    }


# --- list and view (US4) ---
def test_engineer_lists_own_requests_newest_first(api: ApiClient) -> None:
    api.login(ENGINEER)
    create(api)

    data = api.get(f"{BASE}?page_size=5").get_json()

    assert data["total"] == 13
    assert data["page"] == 1
    assert data["pages"] == 3
    assert len(data["items"]) == 5
    assert data["items"][0]["reference"] == "CR-0014"  # CR-0013 is Bob's


def test_engineer_does_not_see_other_engineers_requests(
    api: ApiClient, session: Session
) -> None:
    add_other_engineer(session)
    api.login(OTHER_ENGINEER)

    assert api.get(BASE).get_json()["total"] == 0


@pytest.mark.parametrize("account", [REVIEWER, ADMIN])
def test_reviewers_and_admins_list_all_requests(
    api: ApiClient, account: tuple[str, str]
) -> None:
    api.login(account)

    assert api.get(BASE).get_json()["total"] == 13


def test_list_rejects_an_invalid_page_size(api: ApiClient) -> None:
    api.login(ENGINEER)

    response = api.get(f"{BASE}?page_size=500")

    assert response.status_code == 422
    assert "page_size" in response.get_json()["error"]["fields"]


def test_detail_shows_reviews(api: ApiClient, session: Session) -> None:
    rejected = first_with_status(session, "rejected")
    api.login(ENGINEER)

    data = api.get(f"{BASE}/{rejected.id}").get_json()

    assert data["reviews"][0]["decision"] == "rejected"
    assert data["reviews"][0]["reviewer"]["name"] == "Bob W"
    assert data["reviews"][0]["comment"]
    assert data["actions"] == ["edit"]


def test_engineer_cannot_view_someone_elses_request(
    api: ApiClient, session: Session
) -> None:
    add_other_engineer(session)
    api.login(OTHER_ENGINEER)

    response = api.get(f"{BASE}/1")

    assert response.status_code == 403
    assert response.get_json()["error"]["message"] == (
        "You can only view your own change requests."
    )


def test_reviewer_can_view_any_request_but_has_no_actions(api: ApiClient) -> None:
    api.login(REVIEWER)

    data = api.get(f"{BASE}/1").get_json()

    assert data["reference"] == "CR-0001"
    assert data["actions"] == []


def test_unknown_request_is_404(api: ApiClient) -> None:
    api.login(ENGINEER)

    response = api.get(f"{BASE}/9999")

    assert response.status_code == 404
    assert response.get_json()["error"]["message"] == "Change request not found."


# --- edit (rules 1-3) ---
def test_owner_edits_a_draft(api: ApiClient, session: Session) -> None:
    draft = first_with_status(session, "draft")
    api.login(ENGINEER)

    response = api.patch(
        f"{BASE}/{draft.id}", {"title": "Fix two typos on the appeal page"}
    )

    assert response.status_code == 200
    assert response.get_json()["title"] == "Fix two typos on the appeal page"
    assert audit_actions(session, draft.id)[-1] == "CR_UPDATED"


def test_editing_a_rejected_request_returns_it_to_draft(
    api: ApiClient, session: Session
) -> None:
    rejected = first_with_status(session, "rejected")
    api.login(ENGINEER)

    data = api.patch(
        f"{BASE}/{rejected.id}", {"description": "Scoped to the release bucket only."}
    ).get_json()

    assert data["status"] == "draft"
    assert data["actions"] == ["edit", "submit"]


def test_approved_request_cannot_be_edited(api: ApiClient, session: Session) -> None:
    approved = first_with_status(session, "approved")
    api.login(ENGINEER)

    response = api.patch(f"{BASE}/{approved.id}", {"title": "Sneaky change"})

    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "CONFLICT"
    assert "Only draft and rejected" in response.get_json()["error"]["message"]


def test_edit_needs_at_least_one_field(api: ApiClient, session: Session) -> None:
    draft = first_with_status(session, "draft")
    api.login(ENGINEER)

    response = api.patch(f"{BASE}/{draft.id}", {})

    assert response.status_code == 422
    assert response.get_json()["error"]["fields"] == {
        "_schema": "Change at least one field."
    }


def test_edit_cannot_blank_a_required_field(api: ApiClient, session: Session) -> None:
    draft = first_with_status(session, "draft")
    api.login(ENGINEER)

    response = api.patch(f"{BASE}/{draft.id}", {"title": None})

    assert response.status_code == 422


def test_non_owner_cannot_edit(api: ApiClient, session: Session) -> None:
    draft = first_with_status(session, "draft")
    add_other_engineer(session)
    api.login(OTHER_ENGINEER)

    response = api.patch(f"{BASE}/{draft.id}", {"title": "Not my request"})

    assert response.status_code == 403


# --- submit (US3) ---
def test_matching_request_is_auto_approved(api: ApiClient, session: Session) -> None:
    api.login(ENGINEER)
    created = create(api, standard_change_id=4)

    data = api.post(f"{BASE}/{created['id']}/submit").get_json()

    assert data["status"] == "auto_approved"
    assert data["risk_level"] == "low"
    assert data["actions"] == ["implement"]
    actions = audit_actions(session, created["id"])
    assert actions == ["CR_CREATED", "CR_SUBMITTED", "CR_AUTO_APPROVED"]
    last = session.scalars(
        select(AuditLog)
        .where(AuditLog.action == "CR_AUTO_APPROVED")
        .order_by(AuditLog.id.desc())
    ).first()
    assert json.loads(last.details)["standard_change"] == "SC-004"


def test_something_else_goes_to_review(api: ApiClient, session: Session) -> None:
    api.login(ENGINEER)
    created = create(api, standard_change_id=None)

    data = api.post(f"{BASE}/{created['id']}/submit").get_json()

    assert data["status"] == "pending_review"
    assert data["risk_level"] == "high"
    assert audit_actions(session, created["id"])[-1] == "CR_SENT_FOR_REVIEW"


def test_catalogue_entry_deactivated_after_drafting_goes_to_review(
    api: ApiClient, session: Session
) -> None:
    api.login(ENGINEER)
    created = create(api, standard_change_id=4)
    entry = session.get(StandardChange, 4)
    entry.is_active = False
    session.commit()

    data = api.post(f"{BASE}/{created['id']}/submit").get_json()

    assert data["status"] == "pending_review"
    assert data["risk_level"] == "high"


def test_submitting_twice_is_a_conflict(api: ApiClient) -> None:
    api.login(ENGINEER)
    created = create(api)
    api.post(f"{BASE}/{created['id']}/submit")

    response = api.post(f"{BASE}/{created['id']}/submit")

    assert response.status_code == 409
    assert response.get_json()["error"]["message"] == (
        "CR-0014 cannot be submitted because it is auto-approved."
    )


def test_non_owner_cannot_submit(api: ApiClient, session: Session) -> None:
    draft = first_with_status(session, "draft")
    add_other_engineer(session)
    api.login(OTHER_ENGINEER)

    assert api.post(f"{BASE}/{draft.id}/submit").status_code == 403


# --- implement ---
def test_owner_marks_an_approved_request_implemented(
    api: ApiClient, session: Session
) -> None:
    approved = first_with_status(session, "approved")
    api.login(ENGINEER)

    data = api.post(f"{BASE}/{approved.id}/implement").get_json()

    assert data["status"] == "implemented"
    assert audit_actions(session, approved.id)[-1] == "CR_IMPLEMENTED"


def test_pending_request_cannot_be_implemented(
    api: ApiClient, session: Session
) -> None:
    pending = first_with_status(session, "pending_review")
    api.login(ENGINEER)

    response = api.post(f"{BASE}/{pending.id}/implement")

    assert response.status_code == 409
    assert "pending review" in response.get_json()["error"]["message"]


def test_audit_rows_record_who_and_which_request(
    api: ApiClient, session: Session
) -> None:
    api.login(ENGINEER)
    created = create(api)

    row = session.scalars(
        select(AuditLog).where(AuditLog.change_request_id == created["id"])
    ).one()

    assert row.user_id == 1
    assert json.loads(row.details) == {"reference": "CR-0014"}


# --- reviewers raise requests too (D32) ---
def test_reviewer_raises_and_submits_a_request(api: ApiClient) -> None:
    api.login(REVIEWER)
    created = create(api, standard_change_id=None)

    response = api.post(f"{BASE}/{created['id']}/submit")

    assert response.status_code == 200
    data = response.get_json()
    assert data["requester"]["name"] == "Bob W"
    assert data["status"] == "pending_review"
    assert data["actions"] == []  # cannot review their own request

"""Unit tests for ChangeRequestPolicy (rules 1, 4 and 5)."""

from __future__ import annotations

import pytest

from app.auth.identity import AuthenticatedUser
from app.exceptions import PermissionDeniedError
from app.models import ChangeRequest
from app.models.enums import ChangeStatus as S
from app.models.enums import Role
from app.services.access import Action, ChangeRequestPolicy

ALICE = AuthenticatedUser(1, "Alice W", "alice.w@example.test", Role.ENGINEER)
DAN = AuthenticatedUser(4, "Dan W", "dan.w@example.test", Role.ENGINEER)
BOB = AuthenticatedUser(2, "Bob W", "bob.w@example.test", Role.REVIEWER)
EVE = AuthenticatedUser(3, "Eve W", "eve.w@example.test", Role.ADMIN)

policy = ChangeRequestPolicy()


def change(status: S, requester: AuthenticatedUser = ALICE) -> ChangeRequest:
    return ChangeRequest(
        reference="CR-0001", status=status.value, requester_id=requester.id
    )


@pytest.mark.parametrize(
    ("actor", "scope"), [(ALICE, ALICE.id), (BOB, None), (EVE, None)]
)
def test_only_engineers_are_scoped_to_their_own_requests(actor, scope) -> None:
    assert policy.requester_scope(actor) == scope


def test_an_engineer_cannot_view_someone_elses_request() -> None:
    with pytest.raises(PermissionDeniedError, match="only view your own"):
        policy.require_view(DAN, change(S.DRAFT))


@pytest.mark.parametrize("actor", [ALICE, BOB, EVE])
def test_owner_reviewers_and_admins_can_view(actor) -> None:
    policy.require_view(actor, change(S.DRAFT))


def test_only_the_owner_can_change_a_request() -> None:
    policy.require_owner(ALICE, change(S.DRAFT))
    with pytest.raises(PermissionDeniedError, match="only change your own"):
        policy.require_owner(BOB, change(S.DRAFT))


@pytest.mark.parametrize(
    ("status", "actions"),
    [
        (S.DRAFT, [Action.EDIT, Action.SUBMIT]),
        (S.REJECTED, [Action.EDIT]),
        (S.PENDING_REVIEW, []),
        (S.AUTO_APPROVED, [Action.IMPLEMENT]),
        (S.APPROVED, [Action.IMPLEMENT]),
        (S.IMPLEMENTED, []),
    ],
)
def test_owner_actions_follow_the_workflow(status: S, actions) -> None:
    assert policy.actions(ALICE, change(status)) == actions


def test_another_reviewer_may_review_a_pending_request() -> None:
    assert policy.actions(BOB, change(S.PENDING_REVIEW)) == [Action.REVIEW]


def test_a_reviewer_cannot_review_their_own_request() -> None:
    assert policy.actions(BOB, change(S.PENDING_REVIEW, requester=BOB)) == []


@pytest.mark.parametrize("actor", [EVE, DAN])
def test_admins_and_other_engineers_get_no_actions(actor) -> None:
    assert policy.actions(actor, change(S.PENDING_REVIEW)) == []

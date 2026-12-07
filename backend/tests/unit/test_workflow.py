"""Unit tests for the change request state machine (section 6 workflow)."""

from __future__ import annotations

import pytest

from app.exceptions import ConflictError
from app.models.enums import ChangeStatus as S
from app.services import workflow

ALLOWED = {
    (S.DRAFT, S.SUBMITTED),
    (S.SUBMITTED, S.AUTO_APPROVED),
    (S.SUBMITTED, S.PENDING_REVIEW),
    (S.PENDING_REVIEW, S.APPROVED),
    (S.PENDING_REVIEW, S.REJECTED),
    (S.REJECTED, S.DRAFT),
    (S.AUTO_APPROVED, S.IMPLEMENTED),
    (S.APPROVED, S.IMPLEMENTED),
}


@pytest.mark.parametrize("current", list(S))
@pytest.mark.parametrize("target", list(S))
def test_only_the_diagram_transitions_are_allowed(current: S, target: S) -> None:
    assert workflow.can_transition(current, target) is ((current, target) in ALLOWED)


def test_every_status_has_transitions_and_a_label() -> None:
    assert set(workflow.TRANSITIONS) == set(S)
    assert set(workflow.STATUS_LABELS) == set(S)


def test_invalid_transition_explains_why() -> None:
    with pytest.raises(ConflictError) as error:
        workflow.require_transition(
            "CR-0003", S.AUTO_APPROVED, S.SUBMITTED, "submitted"
        )

    assert error.value.message == (
        "CR-0003 cannot be submitted because it is auto-approved."
    )


def test_valid_transition_does_not_raise() -> None:
    workflow.require_transition("CR-0001", S.DRAFT, S.SUBMITTED, "submitted")


@pytest.mark.parametrize("status", [S.DRAFT, S.REJECTED])
def test_draft_and_rejected_are_editable(status: S) -> None:
    workflow.require_editable("CR-0001", status)


@pytest.mark.parametrize(
    "status", [S.AUTO_APPROVED, S.PENDING_REVIEW, S.APPROVED, S.IMPLEMENTED]
)
def test_other_statuses_cannot_be_edited(status: S) -> None:
    with pytest.raises(ConflictError, match="Only draft and rejected"):
        workflow.require_editable("CR-0001", status)

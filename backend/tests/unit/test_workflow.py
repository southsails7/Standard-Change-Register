"""Unit tests for the change request state machine (section 6 workflow)."""

from __future__ import annotations

import pytest

from app.exceptions import ConflictError
from app.models import ChangeRequest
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


def change(status: S, reference: str = "CR-0001") -> ChangeRequest:
    return ChangeRequest(reference=reference, status=status.value)


@pytest.mark.parametrize("current", list(S))
@pytest.mark.parametrize("target", list(S))
def test_only_the_diagram_transitions_are_allowed(current: S, target: S) -> None:
    assert workflow.can_transition(current, target) is ((current, target) in ALLOWED)


def test_every_status_has_transitions() -> None:
    assert set(workflow.TRANSITIONS) == set(S)


def test_status_labels_match_the_ui() -> None:
    assert S.AUTO_APPROVED.label == "auto-approved"
    assert S.PENDING_REVIEW.label == "pending review"
    assert S.DRAFT.label == "draft"


def test_invalid_transition_explains_why() -> None:
    with pytest.raises(ConflictError) as error:
        workflow.require_transition(
            change(S.AUTO_APPROVED, "CR-0003"), S.SUBMITTED, "submitted"
        )

    assert error.value.message == (
        "CR-0003 cannot be submitted because it is auto-approved."
    )


def test_valid_transition_does_not_raise() -> None:
    workflow.require_transition(change(S.DRAFT), S.SUBMITTED, "submitted")


@pytest.mark.parametrize("status", [S.DRAFT, S.REJECTED])
def test_draft_and_rejected_are_editable(status: S) -> None:
    workflow.require_editable(change(status))


@pytest.mark.parametrize(
    "status", [S.AUTO_APPROVED, S.PENDING_REVIEW, S.APPROVED, S.IMPLEMENTED]
)
def test_other_statuses_cannot_be_edited(status: S) -> None:
    with pytest.raises(ConflictError, match="Only draft and rejected"):
        workflow.require_editable(change(status))

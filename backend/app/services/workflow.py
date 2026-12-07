"""The change request state machine (docs/architecture/workflow.png).

Every status change goes through ``require_transition``, so the allowed
moves are defined once, in ``TRANSITIONS``, and an invalid move always gives
the same kind of error (409 Conflict with a plain-English message).
"""

from __future__ import annotations

from app.exceptions import ConflictError
from app.models.enums import ChangeStatus

S = ChangeStatus

#: Allowed moves from each status. ``SUBMITTED`` is transient: the classifier
#: moves it on to ``AUTO_APPROVED`` or ``PENDING_REVIEW`` straight away.
TRANSITIONS: dict[ChangeStatus, frozenset[ChangeStatus]] = {
    S.DRAFT: frozenset({S.SUBMITTED}),
    S.SUBMITTED: frozenset({S.AUTO_APPROVED, S.PENDING_REVIEW}),
    S.PENDING_REVIEW: frozenset({S.APPROVED, S.REJECTED}),
    S.REJECTED: frozenset({S.DRAFT}),
    S.AUTO_APPROVED: frozenset({S.IMPLEMENTED}),
    S.APPROVED: frozenset({S.IMPLEMENTED}),
    S.IMPLEMENTED: frozenset(),
}

#: Statuses in which the requester may edit a request (business rule 2).
EDITABLE_STATUSES = frozenset({S.DRAFT, S.REJECTED})

#: Status names as users see them (matching the UI's status chips).
STATUS_LABELS: dict[ChangeStatus, str] = {
    S.DRAFT: "draft",
    S.SUBMITTED: "submitted",
    S.AUTO_APPROVED: "auto-approved",
    S.PENDING_REVIEW: "pending review",
    S.APPROVED: "approved",
    S.REJECTED: "rejected",
    S.IMPLEMENTED: "implemented",
}


def can_transition(current: ChangeStatus, target: ChangeStatus) -> bool:
    """True if the workflow allows moving from ``current`` to ``target``."""
    return target in TRANSITIONS[current]


def require_transition(
    reference: str, current: ChangeStatus, target: ChangeStatus, action: str
) -> None:
    """Raise ``ConflictError`` unless ``current`` → ``target`` is allowed.

    Args:
        reference: The request's reference, for the message (e.g. CR-0003).
        current: Its status now.
        target: The status the action would move it to.
        action: What the user tried to do, e.g. "submitted".
    """
    if not can_transition(current, target):
        raise ConflictError(
            f"{reference} cannot be {action} because it is "
            f"{STATUS_LABELS[current]}."
        )


def require_editable(reference: str, current: ChangeStatus) -> None:
    """Raise ``ConflictError`` unless the request can be edited (rule 2)."""
    if current not in EDITABLE_STATUSES:
        raise ConflictError(
            f"{reference} cannot be edited because it is {STATUS_LABELS[current]}. "
            "Only draft and rejected requests can be edited."
        )

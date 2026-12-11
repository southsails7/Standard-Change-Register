"""The change request state machine (docs/architecture/workflow.png)."""

from __future__ import annotations

from app.exceptions import ConflictError
from app.models import ChangeRequest
from app.models.enums import ChangeStatus as S

TRANSITIONS: dict[S, frozenset[S]] = {
    S.DRAFT: frozenset({S.SUBMITTED}),
    S.SUBMITTED: frozenset({S.AUTO_APPROVED, S.PENDING_REVIEW}),
    S.PENDING_REVIEW: frozenset({S.APPROVED, S.REJECTED}),
    S.REJECTED: frozenset({S.DRAFT}),
    S.AUTO_APPROVED: frozenset({S.IMPLEMENTED}),
    S.APPROVED: frozenset({S.IMPLEMENTED}),
    S.IMPLEMENTED: frozenset(),
}

EDITABLE_STATUSES = frozenset({S.DRAFT, S.REJECTED})


def can_transition(current: S, target: S) -> bool:
    return target in TRANSITIONS[current]


def is_editable(status: S) -> bool:
    return status in EDITABLE_STATUSES


def require_transition(change: ChangeRequest, target: S, action: str) -> None:
    """Raise ``ConflictError`` unless the change may move to ``target``.

    ``action`` completes the message, e.g. "CR-0003 cannot be *submitted*".
    """
    if not can_transition(change.current_status, target):
        raise ConflictError(
            f"{change.reference} cannot be {action} because it is "
            f"{change.current_status.label}."
        )


def require_editable(change: ChangeRequest) -> None:
    if not is_editable(change.current_status):
        raise ConflictError(
            f"{change.reference} cannot be edited because it is "
            f"{change.current_status.label}. "
            "Only draft and rejected requests can be edited."
        )

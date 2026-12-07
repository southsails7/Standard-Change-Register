"""Who may see and act on a change request (rules 1, 4 and 5, D32)."""

from __future__ import annotations

import logging
from enum import StrEnum

from app.auth.identity import AuthenticatedUser
from app.exceptions import PermissionDeniedError
from app.models import ChangeRequest
from app.models.enums import ChangeStatus, Role
from app.services import workflow

logger = logging.getLogger(__name__)


class Action(StrEnum):
    """What the UI may offer the signed-in user on a request."""

    EDIT = "edit"
    SUBMIT = "submit"
    IMPLEMENT = "implement"
    REVIEW = "review"


class ChangeRequestPolicy:
    """Engineers work only with their own requests; reviewers and admins see
    everyone's; a reviewer never decides a request they raised."""

    @staticmethod
    def requester_scope(actor: AuthenticatedUser) -> int | None:
        """The requester to filter lists by, or None for everyone's."""
        return actor.id if actor.role is Role.ENGINEER else None

    @staticmethod
    def can_view(actor: AuthenticatedUser, change: ChangeRequest) -> bool:
        return actor.role is not Role.ENGINEER or change.is_raised_by(actor.id)

    @staticmethod
    def can_review(actor: AuthenticatedUser, change: ChangeRequest) -> bool:
        return actor.role is Role.REVIEWER and not change.is_raised_by(actor.id)

    def require_view(self, actor: AuthenticatedUser, change: ChangeRequest) -> None:
        if not self.can_view(actor, change):
            self._refuse(actor, change, "view")

    def require_owner(self, actor: AuthenticatedUser, change: ChangeRequest) -> None:
        if not change.is_raised_by(actor.id):
            self._refuse(actor, change, "change")

    def actions(self, actor: AuthenticatedUser, change: ChangeRequest) -> list[Action]:
        status = change.current_status
        if not change.is_raised_by(actor.id):
            pending = status is ChangeStatus.PENDING_REVIEW
            return [Action.REVIEW] if pending and self.can_review(actor, change) else []
        offered = {
            Action.EDIT: workflow.is_editable(status),
            Action.SUBMIT: workflow.can_transition(status, ChangeStatus.SUBMITTED),
            Action.IMPLEMENT: workflow.can_transition(status, ChangeStatus.IMPLEMENTED),
        }
        return [action for action, allowed in offered.items() if allowed]

    @staticmethod
    def _refuse(actor: AuthenticatedUser, change: ChangeRequest, verb: str) -> None:
        logger.warning(
            "Refused: user %s tried to %s %s, which belongs to user %s",
            actor.id,
            verb,
            change.reference,
            change.requester_id,
        )
        raise PermissionDeniedError(f"You can only {verb} your own change requests.")

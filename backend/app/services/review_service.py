"""Business rules for the security review queue and decisions (US5, US6).

Rules enforced here (section 6):

* 4 - only reviewers use the queue and decide (also checked by the route);
* 5 - a reviewer cannot review their own request: 403 plus ``REVIEW_BLOCKED``;
* 6 - a comment is required to reject (checked by ``ReviewCreate``);
* 7 - only ``pending_review`` requests can be decided, and the check is part
  of the same SQL update, so two reviewers cannot both decide.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from app.auth.identity import AuthenticatedUser
from app.clock import LONDON, Clock
from app.exceptions import ConflictError, NotFoundError, PermissionDeniedError
from app.models import ChangeRequest, Review
from app.models.enums import AuditAction, ChangeStatus, ReviewDecision
from app.repositories.base import UnitOfWork
from app.repositories.change_request_repository import ChangeRequestRepository
from app.repositories.pagination import Page, PageRequest
from app.repositories.review_repository import ReviewRepository
from app.schemas.reviews import ReviewCreate
from app.services import workflow
from app.services.audit_service import AuditService

logger = logging.getLogger(__name__)

NOT_FOUND_MESSAGE = "Change request not found."
OWN_REQUEST_MESSAGE = (
    "You cannot review your own change request. Another reviewer must decide it."
)

#: The status each decision moves a request to.
DECISION_STATUS = {
    ReviewDecision.APPROVED: ChangeStatus.APPROVED,
    ReviewDecision.REJECTED: ChangeStatus.REJECTED,
}
#: The audit action each decision writes.
DECISION_AUDIT = {
    ReviewDecision.APPROVED: AuditAction.CR_APPROVED,
    ReviewDecision.REJECTED: AuditAction.CR_REJECTED,
}


@dataclass(frozen=True)
class QueueItem:
    """A request waiting for review, as one reviewer sees it."""

    change: ChangeRequest
    days_waiting: int
    can_review: bool


class ReviewService:
    """Lists the review queue and records approve or reject decisions."""

    def __init__(
        self,
        change_requests: ChangeRequestRepository,
        reviews: ReviewRepository,
        audit: AuditService,
        unit_of_work: UnitOfWork,
        clock: Clock,
    ) -> None:
        self._change_requests = change_requests
        self._reviews = reviews
        self._audit = audit
        self._uow = unit_of_work
        self._clock = clock

    def queue(self, actor: AuthenticatedUser, page: PageRequest) -> Page[QueueItem]:
        """Pending requests, oldest first, with how long each has waited (US5).

        The reviewer's own requests stay in the queue (so the list matches
        what is pending) but are marked ``can_review=False``.
        """
        result = self._change_requests.list_pending_review(page)
        return Page(
            items=[
                QueueItem(
                    change=change,
                    days_waiting=self._days_waiting(change),
                    can_review=change.requester_id != actor.id,
                )
                for change in result.items
            ],
            total=result.total,
            page=result.page,
            page_size=result.page_size,
        )

    def decide(
        self, actor: AuthenticatedUser, change_id: int, data: ReviewCreate
    ) -> Review:
        """Approve or reject a pending request (US6).

        Raises:
            NotFoundError: no such request.
            PermissionDeniedError: the reviewer raised the request (the
                attempt is audited as ``REVIEW_BLOCKED``).
            ConflictError: the request is not pending review, including when
                another reviewer decided it a moment earlier.
        """
        change = self._change_requests.get(change_id)
        if change is None:
            raise NotFoundError(NOT_FOUND_MESSAGE)
        if change.requester_id == actor.id:
            self._block_own_review(actor, change)
        target = DECISION_STATUS[data.decision]
        workflow.require_transition(
            change.reference, ChangeStatus(change.status), target, "reviewed"
        )
        now = self._clock.now()
        if not self._change_requests.move_if_status(
            change, ChangeStatus.PENDING_REVIEW, target, now
        ):
            self._uow.rollback()
            logger.warning(
                "Review of %s by user %s lost a race with another reviewer",
                change.reference,
                actor.id,
            )
            raise ConflictError(
                f"{change.reference} has already been reviewed by someone else."
            )
        review = self._reviews.add(
            Review(
                change_request_id=change.id,
                reviewer_id=actor.id,
                decision=data.decision.value,
                comment=data.comment,
                decided_at=now,
            )
        )
        details: dict[str, object] = {"reference": change.reference}
        if data.comment:
            details["comment"] = data.comment
        self._audit.record(
            DECISION_AUDIT[data.decision],
            actor.id,
            change_request_id=change.id,
            details=details,
        )
        self._uow.commit()
        logger.info(
            "Change request %s %s by user %s",
            change.reference,
            data.decision.value,
            actor.id,
        )
        return review

    def _block_own_review(
        self, actor: AuthenticatedUser, change: ChangeRequest
    ) -> None:
        """Audit and refuse a reviewer deciding their own request (rule 5).

        The audit row is committed before raising, so the attempt is recorded
        even though the request itself is refused.
        """
        self._audit.record(
            AuditAction.REVIEW_BLOCKED,
            actor.id,
            change_request_id=change.id,
            details={"reference": change.reference, "reason": "own_request"},
        )
        self._uow.commit()
        logger.warning(
            "Refused: user %s tried to review their own request %s",
            actor.id,
            change.reference,
        )
        raise PermissionDeniedError(OWN_REQUEST_MESSAGE)

    def _days_waiting(self, change: ChangeRequest) -> int:
        """Whole days since the request was raised, counted in UK dates."""
        raised_on = change.created_at.astimezone(LONDON).date()
        return max((self._clock.today() - raised_on).days, 0)

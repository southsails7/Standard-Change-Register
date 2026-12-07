"""The security review queue and decisions (US5, US6; rules 4–7)."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from app.auth.identity import AuthenticatedUser
from app.clock import LONDON, Clock
from app.exceptions import ConflictError, NotFoundError, PermissionDeniedError
from app.models import ChangeRequest, Review
from app.models.enums import AuditAction, ChangeStatus
from app.repositories.base import UnitOfWork
from app.repositories.change_request_repository import ChangeRequestRepository
from app.repositories.pagination import Page, PageRequest
from app.repositories.review_repository import ReviewRepository
from app.schemas.reviews import ReviewCreate
from app.services import workflow
from app.services.audit_service import AuditService

logger = logging.getLogger(__name__)

OWN_REQUEST_MESSAGE = (
    "You cannot review your own change request. Another reviewer must decide it."
)


@dataclass(frozen=True)
class QueueItem:
    change: ChangeRequest
    days_waiting: int
    can_review: bool


class ReviewService:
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
        """Pending requests, oldest first. The reviewer's own stay listed but
        are marked ``can_review=False``."""
        return self._change_requests.list_pending_review(page).map(
            lambda change: QueueItem(
                change=change,
                days_waiting=self._days_waiting(change),
                can_review=not change.is_raised_by(actor.id),
            )
        )

    def decide(
        self, actor: AuthenticatedUser, change_id: int, data: ReviewCreate
    ) -> Review:
        """Approve or reject a pending request.

        The status check is part of the UPDATE, so if two reviewers decide at
        once only one succeeds and the other gets ``ConflictError`` (rule 7).
        """
        change = self._change_requests.get(change_id)
        if change is None:
            raise NotFoundError("Change request not found.")
        if change.is_raised_by(actor.id):
            self._block_own_review(actor, change)
        target = data.decision.outcome
        workflow.require_transition(change, target, "reviewed")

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
        details = {"comment": data.comment} if data.comment else {}
        self._audit.record_change(
            data.decision.audit_action, actor.id, change, **details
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
        self._audit.record_change(
            AuditAction.REVIEW_BLOCKED, actor.id, change, reason="own_request"
        )
        self._uow.commit()
        logger.warning(
            "Refused: user %s tried to review their own request %s",
            actor.id,
            change.reference,
        )
        raise PermissionDeniedError(OWN_REQUEST_MESSAGE)

    def _days_waiting(self, change: ChangeRequest) -> int:
        raised_on = change.created_at.astimezone(LONDON).date()
        return max((self._clock.today() - raised_on).days, 0)

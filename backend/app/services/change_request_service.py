"""Business rules for raising and progressing change requests (US2–US4).

Engineers and reviewers can raise requests (D32); reviewers and admins can
view everyone's.

Workflow moves are checked by ``app.services.workflow``; risk is decided by an
injected ``RiskClassifier``; every change is audited through ``AuditService``
and committed once, together with its audit rows.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field, replace
from datetime import date

from app.auth.identity import AuthenticatedUser
from app.clock import Clock
from app.exceptions import NotFoundError, PermissionDeniedError, ValidationFailedError
from app.models import ChangeRequest, Review
from app.models.enums import AuditAction, ChangeStatus, Role
from app.repositories.base import UnitOfWork
from app.repositories.change_request_repository import (
    ChangeRequestFilters,
    ChangeRequestRepository,
)
from app.repositories.pagination import Page, PageRequest
from app.repositories.product_repository import ProductRepository
from app.repositories.review_repository import ReviewRepository
from app.repositories.standard_change_repository import StandardChangeRepository
from app.schemas.change_requests import ChangeRequestCreate, ChangeRequestUpdate
from app.services import workflow
from app.services.audit_service import AuditService
from app.services.references import change_request_reference
from app.services.risk import RiskAssessment, RiskClassifier

logger = logging.getLogger(__name__)

NOT_FOUND_MESSAGE = "Change request not found."
NOT_YOURS_TO_VIEW = "You can only view your own change requests."
NOT_YOURS_TO_CHANGE = "You can only change your own change requests."
INVALID_MESSAGE = "There is a problem with the information you entered."
PAST_DATE_MESSAGE = "Planned date must be today or in the future"

#: Fields an engineer may change on a draft or rejected request.
EDITABLE_FIELDS = (
    "product_id",
    "title",
    "description",
    "planned_date",
    "standard_change_id",
)


class Action:
    """Names of the actions a user may take on a request (sent to the UI)."""

    EDIT = "edit"
    SUBMIT = "submit"
    IMPLEMENT = "implement"
    REVIEW = "review"


@dataclass(frozen=True)
class ChangeRequestRepositories:
    """The repositories this service reads and writes (grouped for tidiness)."""

    change_requests: ChangeRequestRepository
    products: ProductRepository
    standard_changes: StandardChangeRepository
    reviews: ReviewRepository


@dataclass(frozen=True)
class ChangeRequestDetail:
    """A request with its reviews and what the signed-in user may do next."""

    change: ChangeRequest
    reviews: list[Review]
    actions: list[str] = field(default_factory=list)


class ChangeRequestService:
    """Creates, edits, submits and implements change requests."""

    def __init__(
        self,
        repositories: ChangeRequestRepositories,
        classifier: RiskClassifier,
        audit: AuditService,
        unit_of_work: UnitOfWork,
        clock: Clock,
    ) -> None:
        self._repos = repositories
        self._classifier = classifier
        self._audit = audit
        self._uow = unit_of_work
        self._clock = clock

    # --- queries -----------------------------------------------------------
    def list_for(
        self,
        actor: AuthenticatedUser,
        page: PageRequest,
        filters: ChangeRequestFilters | None = None,
    ) -> Page[ChangeRequest]:
        """Requests matching ``filters``, newest first (US4, US8).

        Engineers only ever see their own requests, whatever the filters say;
        reviewers and admins see everyone's.
        """
        scoped = replace(
            filters or ChangeRequestFilters(), requester_id=self._scope(actor)
        )
        return self._repos.change_requests.list_page(page, scoped)

    def counts_for(self, actor: AuthenticatedUser) -> dict[ChangeStatus, int]:
        """Requests per status for the dashboard cards, scoped like the list.

        Every stored status is included (0 if none); ``submitted`` is
        transient, so it is left out.
        """
        counts = self._repos.change_requests.count_by_status(self._scope(actor))
        return {
            status: counts.get(status.value, 0)
            for status in ChangeStatus
            if status is not ChangeStatus.SUBMITTED
        }

    @staticmethod
    def _scope(actor: AuthenticatedUser) -> int | None:
        """Engineers are limited to their own requests (None means all)."""
        return actor.id if actor.role is Role.ENGINEER else None

    def get_for(self, actor: AuthenticatedUser, change_id: int) -> ChangeRequestDetail:
        """Return one request if ``actor`` may see it.

        Raises:
            NotFoundError: no such request.
            PermissionDeniedError: an engineer asked for someone else's request.
        """
        change = self._find(change_id)
        if actor.role is Role.ENGINEER and change.requester_id != actor.id:
            self._refuse(actor, change, "view", NOT_YOURS_TO_VIEW)
        return self._detail(actor, change)

    # --- commands ----------------------------------------------------------
    def create(
        self, actor: AuthenticatedUser, data: ChangeRequestCreate
    ) -> ChangeRequestDetail:
        """Save a new draft with the next CR reference (US2).

        Raises:
            ValidationFailedError: inactive product or standard change, or a
                planned date in the past.
        """
        self._validate_references(data.product_id, data.standard_change_id)
        self._validate_planned_date(data.planned_date)
        number = self._repos.change_requests.highest_reference_number() + 1
        now = self._clock.now()
        change = self._repos.change_requests.add(
            ChangeRequest(
                reference=change_request_reference(number),
                title=data.title,
                description=data.description,
                product_id=data.product_id,
                requester_id=actor.id,
                standard_change_id=data.standard_change_id,
                status=ChangeStatus.DRAFT.value,
                planned_date=data.planned_date,
                created_at=now,
                updated_at=now,
            )
        )
        self._record(AuditAction.CR_CREATED, actor, change)
        self._uow.commit()
        logger.info("Change request %s created by user %s", change.reference, actor.id)
        return self._detail(actor, change)

    def update(
        self, actor: AuthenticatedUser, change_id: int, data: ChangeRequestUpdate
    ) -> ChangeRequestDetail:
        """Edit a draft or rejected request (rules 1–3).

        Editing a rejected request returns it to draft, ready to resubmit
        (workflow: rejected → draft).

        Raises:
            NotFoundError, PermissionDeniedError: as for ``get_for``.
            ConflictError: the request is not draft or rejected.
            ValidationFailedError: invalid product, catalogue entry or date.
        """
        change = self._find_own(actor, change_id)
        workflow.require_editable(change.reference, self._status(change))
        changes = {
            name: getattr(data, name)
            for name in EDITABLE_FIELDS
            if name in data.model_fields_set
            and getattr(data, name) != getattr(change, name)
        }
        self._validate_changes(changes)
        for name, value in changes.items():
            setattr(change, name, value)
        details: dict[str, object] = {"changed": sorted(changes)}
        if self._status(change) is ChangeStatus.REJECTED:
            change.status = ChangeStatus.DRAFT.value
            details["previous_status"] = ChangeStatus.REJECTED.value
        change.updated_at = self._clock.now()
        self._record(AuditAction.CR_UPDATED, actor, change, details)
        self._uow.commit()
        return self._detail(actor, change)

    def submit(self, actor: AuthenticatedUser, change_id: int) -> ChangeRequestDetail:
        """Submit a draft and classify it straight away (US3).

        ``submitted`` is transient: within one transaction the request moves on
        to ``auto_approved`` (low risk) or ``pending_review`` (high risk).

        Raises:
            NotFoundError, PermissionDeniedError: as for ``get_for``.
            ConflictError: the request is not a draft.
            ValidationFailedError: the planned date is now in the past.
        """
        change = self._find_own(actor, change_id)
        workflow.require_transition(
            change.reference, self._status(change), ChangeStatus.SUBMITTED, "submitted"
        )
        self._validate_planned_date(change.planned_date)
        self._move(change, ChangeStatus.SUBMITTED)
        assessment = self._classifier.classify(change)
        self._record(
            AuditAction.CR_SUBMITTED,
            actor,
            change,
            {"standard_change": assessment.standard_change_code},
        )
        self._apply_assessment(actor, change, assessment)
        self._uow.commit()
        logger.info(
            "Change request %s submitted: %s risk, now %s",
            change.reference,
            assessment.risk_level.value,
            change.status,
        )
        return self._detail(actor, change)

    def implement(
        self, actor: AuthenticatedUser, change_id: int
    ) -> ChangeRequestDetail:
        """Mark an auto-approved or approved request as implemented.

        Raises:
            NotFoundError, PermissionDeniedError: as for ``get_for``.
            ConflictError: the request has not been approved.
        """
        change = self._find_own(actor, change_id)
        workflow.require_transition(
            change.reference,
            self._status(change),
            ChangeStatus.IMPLEMENTED,
            "marked as implemented",
        )
        self._move(change, ChangeStatus.IMPLEMENTED)
        self._record(AuditAction.CR_IMPLEMENTED, actor, change)
        self._uow.commit()
        return self._detail(actor, change)

    # --- lookups and permissions -------------------------------------------
    def _find(self, change_id: int) -> ChangeRequest:
        """Return the request or raise ``NotFoundError``."""
        change = self._repos.change_requests.get(change_id)
        if change is None:
            raise NotFoundError(NOT_FOUND_MESSAGE)
        return change

    def _find_own(self, actor: AuthenticatedUser, change_id: int) -> ChangeRequest:
        """Return the request if ``actor`` raised it (business rule 1)."""
        change = self._find(change_id)
        if change.requester_id != actor.id:
            self._refuse(actor, change, "change", NOT_YOURS_TO_CHANGE)
        return change

    def _refuse(
        self, actor: AuthenticatedUser, change: ChangeRequest, verb: str, message: str
    ) -> None:
        """Log a refused action and raise ``PermissionDeniedError``."""
        logger.warning(
            "Refused: user %s tried to %s %s, which belongs to user %s",
            actor.id,
            verb,
            change.reference,
            change.requester_id,
        )
        raise PermissionDeniedError(message)

    def available_actions(
        self, actor: AuthenticatedUser, change: ChangeRequest
    ) -> list[str]:
        """What ``actor`` may do next with ``change``, from the workflow rules.

        The requester may edit, submit or implement it; another reviewer may
        review it while it is pending (a reviewer never reviews their own).
        """
        status = self._status(change)
        if change.requester_id != actor.id:
            if actor.role is Role.REVIEWER and status is ChangeStatus.PENDING_REVIEW:
                return [Action.REVIEW]
            return []
        actions = []
        if status in workflow.EDITABLE_STATUSES:
            actions.append(Action.EDIT)
        if workflow.can_transition(status, ChangeStatus.SUBMITTED):
            actions.append(Action.SUBMIT)
        if workflow.can_transition(status, ChangeStatus.IMPLEMENTED):
            actions.append(Action.IMPLEMENT)
        return actions

    # --- validation ----------------------------------------------------------
    def _validate_changes(self, changes: dict[str, object]) -> None:
        """Validate only the fields being changed."""
        product_id = changes.get("product_id")
        standard_change_id = changes.get("standard_change_id")
        self._validate_references(
            product_id if isinstance(product_id, int) else None,
            standard_change_id if isinstance(standard_change_id, int) else None,
        )
        planned_date = changes.get("planned_date")
        if isinstance(planned_date, date):
            self._validate_planned_date(planned_date)

    def _validate_references(
        self, product_id: int | None, standard_change_id: int | None
    ) -> None:
        """The product and catalogue entry must exist and be active (rule 9)."""
        fields: dict[str, str] = {}
        if product_id is not None:
            product = self._repos.products.get(product_id)
            if product is None or not product.is_active:
                fields["product_id"] = "Select a product from the list"
        if standard_change_id is not None:
            entry = self._repos.standard_changes.get(standard_change_id)
            if entry is None or not entry.is_active:
                fields["standard_change_id"] = (
                    "Select a type of change from the list, or choose Something else"
                )
        if fields:
            raise ValidationFailedError(INVALID_MESSAGE, fields=fields)

    def _validate_planned_date(self, planned_date: date) -> None:
        """Planned date must be today or later, in UK time (rule 3)."""
        if planned_date < self._clock.today():
            raise ValidationFailedError(
                INVALID_MESSAGE, fields={"planned_date": PAST_DATE_MESSAGE}
            )

    # --- helpers -------------------------------------------------------------
    def _apply_assessment(
        self,
        actor: AuthenticatedUser,
        change: ChangeRequest,
        assessment: RiskAssessment,
    ) -> None:
        """Store the classification and move to the matching status."""
        change.risk_level = assessment.risk_level.value
        self._move(change, assessment.status)
        if assessment.status is ChangeStatus.AUTO_APPROVED:
            self._record(
                AuditAction.CR_AUTO_APPROVED,
                actor,
                change,
                {"standard_change": assessment.standard_change_code},
            )
        else:
            details: dict[str, object] = {"reason": assessment.reason}
            if assessment.standard_change_code:
                details["standard_change"] = assessment.standard_change_code
            self._record(AuditAction.CR_SENT_FOR_REVIEW, actor, change, details)

    def _move(self, change: ChangeRequest, target: ChangeStatus) -> None:
        """Change status (callers have already checked the transition)."""
        change.status = target.value
        change.updated_at = self._clock.now()

    def _record(
        self,
        action: AuditAction,
        actor: AuthenticatedUser,
        change: ChangeRequest,
        details: dict[str, object] | None = None,
    ) -> None:
        """Audit an action on ``change``, always including its reference."""
        self._audit.record(
            action,
            actor.id,
            change_request_id=change.id,
            details={"reference": change.reference, **(details or {})},
        )

    def _detail(
        self, actor: AuthenticatedUser, change: ChangeRequest
    ) -> ChangeRequestDetail:
        """Bundle a request with its reviews and the actor's next actions."""
        return ChangeRequestDetail(
            change=change,
            reviews=self._repos.reviews.list_for_change_request(change.id),
            actions=self.available_actions(actor, change),
        )

    @staticmethod
    def _status(change: ChangeRequest) -> ChangeStatus:
        """The request's status as an enum."""
        return ChangeStatus(change.status)

"""Raising and progressing change requests (US2–US4)."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field, replace
from datetime import date

from app.auth.identity import AuthenticatedUser
from app.clock import Clock
from app.exceptions import NotFoundError, ValidationFailedError
from app.models import ChangeRequest, Review
from app.models.enums import AuditAction, ChangeStatus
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
from app.services.access import Action, ChangeRequestPolicy
from app.services.audit_service import AuditService
from app.services.references import change_request_reference
from app.services.risk import RiskAssessment, RiskClassifier

logger = logging.getLogger(__name__)

INVALID_MESSAGE = "There is a problem with the information you entered."
EDITABLE_FIELDS = (
    "product_id",
    "title",
    "description",
    "planned_date",
    "standard_change_id",
)


@dataclass(frozen=True)
class ChangeRequestRepositories:
    change_requests: ChangeRequestRepository
    products: ProductRepository
    standard_changes: StandardChangeRepository
    reviews: ReviewRepository


@dataclass(frozen=True)
class ChangeRequestDetail:
    """A request with its reviews and what the signed-in user may do next."""

    change: ChangeRequest
    reviews: list[Review]
    actions: list[Action] = field(default_factory=list)


class ChangeRequestService:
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
        self._policy = ChangeRequestPolicy()

    def list_for(
        self,
        actor: AuthenticatedUser,
        page: PageRequest,
        filters: ChangeRequestFilters | None = None,
    ) -> Page[ChangeRequest]:
        """Newest first. Engineers only see their own, whatever the filters."""
        scoped = replace(
            filters or ChangeRequestFilters(),
            requester_id=self._policy.requester_scope(actor),
        )
        return self._repos.change_requests.list_page(page, scoped)

    def counts_for(self, actor: AuthenticatedUser) -> dict[ChangeStatus, int]:
        """Requests per stored status, scoped like the list."""
        counts = self._repos.change_requests.count_by_status(
            self._policy.requester_scope(actor)
        )
        return {
            status: counts.get(status.value, 0)
            for status in ChangeStatus
            if status is not ChangeStatus.SUBMITTED
        }

    def get_for(self, actor: AuthenticatedUser, change_id: int) -> ChangeRequestDetail:
        change = self._find(change_id)
        self._policy.require_view(actor, change)
        return self._detail(actor, change)

    def available_actions(
        self, actor: AuthenticatedUser, change: ChangeRequest
    ) -> list[Action]:
        return self._policy.actions(actor, change)

    def create(
        self, actor: AuthenticatedUser, data: ChangeRequestCreate
    ) -> ChangeRequestDetail:
        """Save a new draft with the next CR reference."""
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
        self._audit.record_change(AuditAction.CR_CREATED, actor.id, change)
        self._uow.commit()
        logger.info("Change request %s created by user %s", change.reference, actor.id)
        return self._detail(actor, change)

    def update(
        self, actor: AuthenticatedUser, change_id: int, data: ChangeRequestUpdate
    ) -> ChangeRequestDetail:
        """Edit a draft or rejected request. A rejected one returns to draft."""
        change = self._find_own(actor, change_id)
        workflow.require_editable(change)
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
        if change.current_status is ChangeStatus.REJECTED:
            details["previous_status"] = ChangeStatus.REJECTED.value
            change.move_to(ChangeStatus.DRAFT, self._clock.now())
        else:
            change.updated_at = self._clock.now()
        self._audit.record_change(AuditAction.CR_UPDATED, actor.id, change, **details)
        self._uow.commit()
        return self._detail(actor, change)

    def submit(self, actor: AuthenticatedUser, change_id: int) -> ChangeRequestDetail:
        """Submit a draft and classify it in the same transaction."""
        change = self._find_own(actor, change_id)
        workflow.require_transition(change, ChangeStatus.SUBMITTED, "submitted")
        self._validate_planned_date(change.planned_date)
        change.move_to(ChangeStatus.SUBMITTED, self._clock.now())

        assessment = self._classifier.classify(change)
        self._audit.record_change(
            AuditAction.CR_SUBMITTED,
            actor.id,
            change,
            standard_change=assessment.standard_change_code,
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
        change = self._find_own(actor, change_id)
        workflow.require_transition(
            change, ChangeStatus.IMPLEMENTED, "marked as implemented"
        )
        change.move_to(ChangeStatus.IMPLEMENTED, self._clock.now())
        self._audit.record_change(AuditAction.CR_IMPLEMENTED, actor.id, change)
        self._uow.commit()
        return self._detail(actor, change)

    def _find(self, change_id: int) -> ChangeRequest:
        change = self._repos.change_requests.get(change_id)
        if change is None:
            raise NotFoundError("Change request not found.")
        return change

    def _find_own(self, actor: AuthenticatedUser, change_id: int) -> ChangeRequest:
        change = self._find(change_id)
        self._policy.require_owner(actor, change)
        return change

    def _validate_changes(self, changes: dict[str, object]) -> None:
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
        problems: dict[str, str] = {}
        if product_id is not None:
            product = self._repos.products.get(product_id)
            if product is None or not product.is_active:
                problems["product_id"] = "Select a product from the list"
        if standard_change_id is not None:
            entry = self._repos.standard_changes.get(standard_change_id)
            if entry is None or not entry.is_active:
                problems["standard_change_id"] = (
                    "Select a type of change from the list, or choose Something else"
                )
        if problems:
            raise ValidationFailedError(INVALID_MESSAGE, fields=problems)

    def _validate_planned_date(self, planned_date: date) -> None:
        if planned_date < self._clock.today():
            raise ValidationFailedError(
                INVALID_MESSAGE,
                fields={"planned_date": "Planned date must be today or in the future"},
            )

    def _apply_assessment(
        self,
        actor: AuthenticatedUser,
        change: ChangeRequest,
        assessment: RiskAssessment,
    ) -> None:
        change.risk_level = assessment.risk_level.value
        change.move_to(assessment.status, self._clock.now())
        if assessment.status is ChangeStatus.AUTO_APPROVED:
            self._audit.record_change(
                AuditAction.CR_AUTO_APPROVED,
                actor.id,
                change,
                standard_change=assessment.standard_change_code,
            )
            return
        details: dict[str, object] = {"reason": assessment.reason}
        if assessment.standard_change_code:
            details["standard_change"] = assessment.standard_change_code
        self._audit.record_change(
            AuditAction.CR_SENT_FOR_REVIEW, actor.id, change, **details
        )

    def _detail(
        self, actor: AuthenticatedUser, change: ChangeRequest
    ) -> ChangeRequestDetail:
        return ChangeRequestDetail(
            change=change,
            reviews=self._repos.reviews.list_for_change_request(change.id),
            actions=self._policy.actions(actor, change),
        )

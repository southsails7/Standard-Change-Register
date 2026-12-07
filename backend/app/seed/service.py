"""Loads the demo data in ``app/seed/data.py`` into an empty database."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.clock import Clock
from app.models import ChangeRequest, Product, Review, StandardChange, User
from app.models.enums import AuditAction, ChangeStatus, ReviewDecision
from app.repositories.base import UnitOfWork
from app.repositories.change_request_repository import ChangeRequestRepository
from app.repositories.product_repository import ProductRepository
from app.repositories.review_repository import ReviewRepository
from app.repositories.standard_change_repository import StandardChangeRepository
from app.repositories.user_repository import UserRepository
from app.seed import data
from app.services.audit_service import AuditService
from app.services.passwords import PasswordHasher
from app.services.references import change_request_reference, standard_change_code
from app.services.risk import RiskAssessment, RiskClassifier

logger = logging.getLogger(__name__)

#: When the admin set up the products and catalogue, relative to today.
CATALOGUE_CREATED_DAYS_AGO = 30
#: Statuses reached by a successful review.
_REVIEWED_STATUSES = {
    ChangeStatus.APPROVED,
    ChangeStatus.REJECTED,
    ChangeStatus.IMPLEMENTED,
}


@dataclass(frozen=True)
class SeedRepositories:
    """The repositories the seed writes through (grouped to keep it tidy)."""

    users: UserRepository
    products: ProductRepository
    standard_changes: StandardChangeRepository
    change_requests: ChangeRequestRepository
    reviews: ReviewRepository


class SeedService:
    """Inserts the demo users, products, catalogue, change requests, reviews
    and their audit trail, all in one transaction."""

    def __init__(
        self,
        repositories: SeedRepositories,
        classifier: RiskClassifier,
        audit: AuditService,
        unit_of_work: UnitOfWork,
        hasher: PasswordHasher,
        clock: Clock,
        passwords: Mapping[str, str | None],
    ) -> None:
        self._repos = repositories
        self._classifier = classifier
        self._audit = audit
        self._uow = unit_of_work
        self._hasher = hasher
        self._clock = clock
        self._passwords = passwords

    def run(self) -> bool:
        """Seed the database if it has no users.

        Returns:
            True if data was inserted, False if the database was not empty.

        Raises:
            RuntimeError: a demo password environment variable is missing.
        """
        if self._repos.users.count() > 0:
            logger.info("Seed skipped: the database already contains data")
            return False
        self._check_passwords()
        users = self._seed_users()
        admin_id = users["admin"].id
        products = self._seed_products(users, admin_id)
        catalogue = self._seed_standard_changes(admin_id)
        for number, item in enumerate(data.CHANGE_REQUESTS, start=1):
            self._seed_change_request(number, item, users, products, catalogue)
        self._seed_login_history(users)
        self._uow.commit()
        logger.info(
            "Seed complete: %s users, %s products, %s standard changes, "
            "%s change requests",
            len(users),
            len(products),
            len(catalogue),
            len(data.CHANGE_REQUESTS),
        )
        return True

    # --- steps -------------------------------------------------------------
    def _check_passwords(self) -> None:
        """Fail early, naming every missing demo password variable."""
        missing = [
            user.password_setting
            for user in data.USERS
            if not self._passwords.get(user.password_setting)
        ]
        if missing:
            raise RuntimeError(
                "Set these environment variables before seeding: " + ", ".join(missing)
            )

    def _seed_users(self) -> dict[str, User]:
        """Create the demo accounts with hashed passwords."""
        created_at = self._days_ago(CATALOGUE_CREATED_DAYS_AGO + 1)
        users: dict[str, User] = {}
        for item in data.USERS:
            password = self._passwords[item.password_setting]
            assert password is not None  # checked by _check_passwords
            users[item.key] = self._repos.users.add(
                User(
                    name=item.name,
                    email=item.email,
                    role=item.role.value,
                    password_hash=self._hasher.hash(password),
                    created_at=created_at,
                )
            )
        return users

    def _seed_products(
        self, users: dict[str, User], admin_id: int
    ) -> dict[str, Product]:
        """Create the products and their PRODUCT_CREATED audit rows."""
        at = self._days_ago(CATALOGUE_CREATED_DAYS_AGO)
        products: dict[str, Product] = {}
        for item in data.PRODUCTS:
            product = self._repos.products.add(
                Product(
                    name=item.name,
                    description=item.description,
                    owner_id=users[item.owner].id,
                    created_at=at,
                )
            )
            products[item.name] = product
            self._audit.record(
                AuditAction.PRODUCT_CREATED,
                admin_id,
                details={"product": item.name},
                at=at,
            )
        return products

    def _seed_standard_changes(self, admin_id: int) -> dict[str, StandardChange]:
        """Create the catalogue (SC-001 ...), deactivating retired entries."""
        at = self._days_ago(CATALOGUE_CREATED_DAYS_AGO)
        catalogue: dict[str, StandardChange] = {}
        for number, item in enumerate(data.STANDARD_CHANGES, start=1):
            code = standard_change_code(number)
            entry = self._repos.standard_changes.add(
                StandardChange(
                    code=code,
                    title=item.title,
                    description=item.description,
                    is_active=item.is_active,
                    created_by=admin_id,
                    created_at=at,
                )
            )
            catalogue[code] = entry
            self._audit.record(
                AuditAction.SC_CREATED,
                admin_id,
                details={"code": code, "title": item.title},
                at=at,
            )
            if not item.is_active:
                self._audit.record(
                    AuditAction.SC_DEACTIVATED,
                    admin_id,
                    details={"code": code},
                    at=at + timedelta(days=10),
                )
        return catalogue

    def _seed_change_request(
        self,
        number: int,
        item: data.SeedChangeRequest,
        users: dict[str, User],
        products: dict[str, Product],
        catalogue: dict[str, StandardChange],
    ) -> None:
        """Create one change request with its review and audit history.

        Submitted requests are classified by the same ``RiskClassifier`` the
        app uses, so seeded risk levels always follow the real rule.
        """
        created_at = self._days_ago(item.created_days_ago)
        standard_change = (
            catalogue[item.standard_change] if item.standard_change else None
        )
        requester = users[item.requester]
        change = self._repos.change_requests.add(
            ChangeRequest(
                reference=change_request_reference(number),
                title=item.title,
                description=item.description,
                product_id=products[item.product].id,
                requester_id=requester.id,
                standard_change_id=standard_change.id if standard_change else None,
                status=item.status.value,
                planned_date=self._clock.today() + timedelta(days=item.planned_in_days),
                created_at=created_at,
                updated_at=created_at,
            )
        )
        self._record(AuditAction.CR_CREATED, requester.id, change, created_at)
        if item.status is ChangeStatus.DRAFT:
            return
        assessment = self._classifier.classify(change)
        change.risk_level = assessment.risk_level.value
        submitted_at = created_at + timedelta(minutes=5)
        self._record_submission(change, requester.id, assessment, submitted_at)
        if item.review is not None:
            self._seed_review(change, item.review, users)
        if item.status is ChangeStatus.IMPLEMENTED:
            implemented_at = self._clock.now().replace(microsecond=0) - timedelta(
                days=max(item.created_days_ago - 8, 1)
            )
            self._record(
                AuditAction.CR_IMPLEMENTED, requester.id, change, implemented_at
            )

    def _record_submission(
        self,
        change: ChangeRequest,
        requester_id: int,
        assessment: RiskAssessment,
        at: datetime,
    ) -> None:
        """Audit the submit and the classifier's outcome (as the app does)."""
        code = assessment.standard_change_code
        self._record(
            AuditAction.CR_SUBMITTED,
            requester_id,
            change,
            at,
            {"standard_change": code},
        )
        if assessment.status is ChangeStatus.AUTO_APPROVED:
            self._record(
                AuditAction.CR_AUTO_APPROVED,
                requester_id,
                change,
                at,
                {"standard_change": code},
            )
        else:
            self._record(
                AuditAction.CR_SENT_FOR_REVIEW,
                requester_id,
                change,
                at,
                {"reason": assessment.reason},
            )

    def _seed_review(
        self, change: ChangeRequest, review: data.SeedReview, users: dict[str, User]
    ) -> None:
        """Create the review row and its CR_APPROVED / CR_REJECTED audit row."""
        decided_at = self._days_ago(review.days_ago)
        reviewer_id = users[review.reviewer].id
        self._repos.reviews.add(
            Review(
                change_request_id=change.id,
                reviewer_id=reviewer_id,
                decision=review.decision.value,
                comment=review.comment,
                decided_at=decided_at,
            )
        )
        action = (
            AuditAction.CR_APPROVED
            if review.decision is ReviewDecision.APPROVED
            else AuditAction.CR_REJECTED
        )
        details = {"comment": review.comment} if review.comment else None
        self._record(action, reviewer_id, change, decided_at, details)

    def _seed_login_history(self, users: dict[str, User]) -> None:
        """A few sign-in events so the audit log shows every kind of entry."""
        at = self._days_ago(1)
        engineer = users["engineer"].id
        self._audit.record(
            AuditAction.LOGIN_FAILED,
            engineer,
            details={"reason": "incorrect_password", "attempt": 1, "max_attempts": 5},
            at=at,
        )
        self._audit.record(
            AuditAction.LOGIN_SUCCESS, engineer, at=at + timedelta(minutes=1)
        )

    # --- helpers -----------------------------------------------------------
    def _record(
        self,
        action: AuditAction,
        user_id: int,
        change: ChangeRequest,
        at: datetime,
        details: dict[str, object] | None = None,
    ) -> None:
        """Audit an action on a change request at a given time (with its
        reference, as ``ChangeRequestService`` does)."""
        self._audit.record(
            action,
            user_id,
            change_request_id=change.id,
            details={"reference": change.reference, **(details or {})},
            at=at,
        )

    def _days_ago(self, days: int) -> datetime:
        """A timestamp ``days`` before now (whole seconds, for tidy display)."""
        return self._clock.now().replace(microsecond=0) - timedelta(days=days)

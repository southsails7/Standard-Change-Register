"""Fixed sets of values, stored as TEXT and enforced by CHECK constraints."""

from __future__ import annotations

from enum import StrEnum


class Role(StrEnum):
    ENGINEER = "engineer"
    REVIEWER = "reviewer"
    ADMIN = "admin"


class ChangeStatus(StrEnum):
    """Workflow states. ``SUBMITTED`` is transient: classification moves the
    request on to ``AUTO_APPROVED`` or ``PENDING_REVIEW`` in the same
    transaction."""

    DRAFT = "draft"
    SUBMITTED = "submitted"
    AUTO_APPROVED = "auto_approved"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    IMPLEMENTED = "implemented"

    @property
    def label(self) -> str:
        """The name users see, matching the UI's status chips."""
        if self is ChangeStatus.AUTO_APPROVED:
            return "auto-approved"
        return self.value.replace("_", " ")


class RiskLevel(StrEnum):

    LOW = "low"
    HIGH = "high"


class ReviewDecision(StrEnum):
    APPROVED = "approved"
    REJECTED = "rejected"

    @property
    def outcome(self) -> ChangeStatus:
        return ChangeStatus(self.value)

    @property
    def audit_action(self) -> AuditAction:
        return AuditAction(f"CR_{self.name}")


class AuditAction(StrEnum):

    LOGIN_SUCCESS = "LOGIN_SUCCESS"
    LOGIN_FAILED = "LOGIN_FAILED"
    ACCOUNT_LOCKED = "ACCOUNT_LOCKED"
    LOGOUT = "LOGOUT"
    CR_CREATED = "CR_CREATED"
    CR_UPDATED = "CR_UPDATED"
    CR_SUBMITTED = "CR_SUBMITTED"
    CR_AUTO_APPROVED = "CR_AUTO_APPROVED"
    CR_SENT_FOR_REVIEW = "CR_SENT_FOR_REVIEW"
    CR_APPROVED = "CR_APPROVED"
    CR_REJECTED = "CR_REJECTED"
    CR_IMPLEMENTED = "CR_IMPLEMENTED"
    REVIEW_BLOCKED = "REVIEW_BLOCKED"
    PRODUCT_CREATED = "PRODUCT_CREATED"
    PRODUCT_UPDATED = "PRODUCT_UPDATED"
    PRODUCT_DEACTIVATED = "PRODUCT_DEACTIVATED"
    PRODUCT_REACTIVATED = "PRODUCT_REACTIVATED"
    SC_CREATED = "SC_CREATED"
    SC_UPDATED = "SC_UPDATED"
    SC_DEACTIVATED = "SC_DEACTIVATED"
    SC_REACTIVATED = "SC_REACTIVATED"
    AUDIT_EXPORTED = "AUDIT_EXPORTED"


def check_in(column: str, enum: type[StrEnum]) -> str:
    """SQL for ``column IN ('a', 'b', ...)`` from an enum's values."""
    values = ", ".join(f"'{member.value}'" for member in enum)
    return f"{column} IN ({values})"

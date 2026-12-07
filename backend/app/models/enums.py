"""Fixed sets of values used across the app.

SQLite has no enum type, so these values are stored as TEXT and enforced with
CHECK constraints built from the same enums (see ``check_in``). Keeping one
definition means the database, services and API can never disagree.
"""

from __future__ import annotations

from enum import StrEnum


class Role(StrEnum):
    """What a user is allowed to do."""

    ENGINEER = "engineer"
    REVIEWER = "reviewer"
    ADMIN = "admin"


class ChangeStatus(StrEnum):
    """Change request workflow states (see docs/architecture/workflow.png).

    ``SUBMITTED`` is transient: on submit the classifier runs immediately and
    the request moves to ``AUTO_APPROVED`` or ``PENDING_REVIEW`` in the same
    transaction.
    """

    DRAFT = "draft"
    SUBMITTED = "submitted"
    AUTO_APPROVED = "auto_approved"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    IMPLEMENTED = "implemented"


class RiskLevel(StrEnum):
    """Result of risk classification."""

    LOW = "low"
    HIGH = "high"


class ReviewDecision(StrEnum):
    """A security reviewer's decision."""

    APPROVED = "approved"
    REJECTED = "rejected"


class AuditAction(StrEnum):
    """Every action written to the audit log (UPPER_SNAKE_CASE)."""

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
    """Return SQL for ``column IN ('a', 'b', ...)`` from an enum's values."""
    values = ", ".join(f"'{member.value}'" for member in enum)
    return f"{column} IN ({values})"

"""Schemas for the review queue and review decisions (US5, US6)."""

from __future__ import annotations

from pydantic import Field, ValidationInfo, field_validator

from app.models.enums import ReviewDecision
from app.schemas.base import RequestSchema
from app.schemas.change_requests import ChangeRequestResponse

COMMENT_MIN, COMMENT_MAX = 10, 1000
COMMENT_REQUIRED_MESSAGE = "Enter a comment explaining why you are rejecting it"


class ReviewCreate(RequestSchema):
    """Body of ``POST /api/change-requests/<id>/reviews``.

    A comment is optional when approving and required when rejecting
    (business rule 6). When given, it must be 10 to 1000 characters.
    """

    decision: ReviewDecision = Field(title="Decision")
    comment: str | None = Field(
        default=None,
        min_length=COMMENT_MIN,
        max_length=COMMENT_MAX,
        title="Comment",
        validate_default=True,
    )

    @field_validator("comment", mode="before")
    @classmethod
    def blank_means_no_comment(cls, value: object) -> object:
        """Treat an empty or whitespace-only comment as no comment."""
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("comment")
    @classmethod
    def required_to_reject(cls, value: str | None, info: ValidationInfo) -> str | None:
        """Rejecting needs a reason, so the engineer knows what to fix."""
        if value is None and info.data.get("decision") is ReviewDecision.REJECTED:
            raise ValueError(COMMENT_REQUIRED_MESSAGE)
        return value


class QueueItemResponse(ChangeRequestResponse):
    """A request in the review queue.

    ``can_review`` is false for the reviewer's own requests (rule 5), so the
    UI can explain why it offers no decision.
    """

    days_waiting: int
    can_review: bool

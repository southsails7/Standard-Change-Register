"""The ``reviews`` table."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.clock import utc_now
from app.models.base import Base
from app.models.change_request import ChangeRequest
from app.models.enums import ReviewDecision, check_in
from app.models.types import UTCDateTime
from app.models.user import User


class Review(Base):
    """A security reviewer's decision on a high-risk change request.

    The database itself refuses a rejection without a comment, as a second
    line of defence behind the service-layer rule.
    """

    __tablename__ = "reviews"
    __table_args__ = (
        CheckConstraint(check_in("decision", ReviewDecision), name="decision"),
        CheckConstraint(
            "decision = 'approved' OR comment IS NOT NULL",
            name="comment_required_to_reject",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    change_request_id: Mapped[int] = mapped_column(
        ForeignKey("change_requests.id"), nullable=False, index=True
    )
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    decision: Mapped[str] = mapped_column(String(10), nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utc_now
    )

    change_request: Mapped[ChangeRequest] = relationship()
    reviewer: Mapped[User] = relationship()

    def __repr__(self) -> str:
        return f"<Review {self.id} {self.decision}>"

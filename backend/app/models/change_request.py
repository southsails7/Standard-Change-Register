"""The ``change_requests`` table."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.clock import utc_now
from app.models.base import Base, CreatedAtMixin
from app.models.enums import ChangeStatus, RiskLevel, check_in
from app.models.product import Product
from app.models.standard_change import StandardChange
from app.models.types import UTCDateTime
from app.models.user import User


class ChangeRequest(CreatedAtMixin, Base):
    """A request to make a production change.

    ``risk_level`` records the classification made at submit time (NULL for
    drafts), so it stays correct if the catalogue changes later.
    """

    __tablename__ = "change_requests"
    __table_args__ = (
        CheckConstraint(check_in("status", ChangeStatus), name="status"),
        CheckConstraint(check_in("risk_level", RiskLevel), name="risk_level"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    reference: Mapped[str] = mapped_column(String(10), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"), nullable=False, index=True
    )
    requester_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    standard_change_id: Mapped[int | None] = mapped_column(
        ForeignKey("standard_changes.id"), nullable=True
    )
    risk_level: Mapped[str | None] = mapped_column(String(10), nullable=True)
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=ChangeStatus.DRAFT.value,
        index=True,
    )
    planned_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utc_now, onupdate=utc_now
    )

    product: Mapped[Product] = relationship()
    requester: Mapped[User] = relationship()
    standard_change: Mapped[StandardChange | None] = relationship()

    @property
    def current_status(self) -> ChangeStatus:
        return ChangeStatus(self.status)

    def is_raised_by(self, user_id: int) -> bool:
        return self.requester_id == user_id

    def move_to(self, status: ChangeStatus, at: datetime) -> None:
        """Change status. Callers check the move with ``workflow`` first."""
        self.status = status.value
        self.updated_at = at

    def __repr__(self) -> str:
        return f"<ChangeRequest {self.reference} {self.status}>"

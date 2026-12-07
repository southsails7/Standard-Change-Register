"""The ``audit_logs`` table (insert-only)."""

from __future__ import annotations

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin
from app.models.change_request import ChangeRequest
from app.models.user import User


class AuditLog(CreatedAtMixin, Base):
    """One recorded action.

    Insert-only: the application has no code path that updates or deletes
    these rows, and database triggers (see the initial migration) raise an
    error on any UPDATE or DELETE.
    """

    __tablename__ = "audit_logs"
    # The audit log screen sorts and filters by time.
    __table_args__ = (Index("ix_audit_logs_created_at", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    change_request_id: Mapped[int | None] = mapped_column(
        ForeignKey("change_requests.id"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)

    user: Mapped[User] = relationship()
    change_request: Mapped[ChangeRequest | None] = relationship()

    def __repr__(self) -> str:
        return f"<AuditLog {self.id} {self.action}>"

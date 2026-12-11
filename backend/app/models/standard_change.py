"""The ``standard_changes`` table (the pre-approved catalogue)."""

from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import ActivatableMixin, Base, CreatedAtMixin
from app.models.enums import AuditAction
from app.models.user import User


class StandardChange(ActivatableMixin, CreatedAtMixin, Base):
    """A pre-approved type of low-risk change, such as "SC-004 Minor UI change"."""

    __tablename__ = "standard_changes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )

    creator: Mapped[User | None] = relationship()

    EDITABLE_FIELDS = ("title", "description")
    UPDATED = AuditAction.SC_UPDATED
    DEACTIVATED = AuditAction.SC_DEACTIVATED
    REACTIVATED = AuditAction.SC_REACTIVATED

    def audit_identity(self) -> dict[str, object]:
        return {"code": self.code}

    def __repr__(self) -> str:
        return f"<StandardChange {self.code} {self.title}>"

"""The ``products`` table."""

from __future__ import annotations

from sqlalchemy import ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import ActivatableMixin, Base, CreatedAtMixin
from app.models.enums import AuditAction
from app.models.user import User


class Product(ActivatableMixin, CreatedAtMixin, Base):
    """A service that changes are made to (for example "Case Portal")."""

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    owner: Mapped[User | None] = relationship()

    EDITABLE_FIELDS = ("name", "description")
    UPDATED = AuditAction.PRODUCT_UPDATED
    DEACTIVATED = AuditAction.PRODUCT_DEACTIVATED
    REACTIVATED = AuditAction.PRODUCT_REACTIVATED

    def audit_identity(self) -> dict[str, object]:
        return {"product": self.name}

    def __repr__(self) -> str:
        return f"<Product {self.id} {self.name}>"


#: "case portal" and "Case Portal" are the same product (migration 0002).
Index("uq_products_name_lower", func.lower(Product.name), unique=True)

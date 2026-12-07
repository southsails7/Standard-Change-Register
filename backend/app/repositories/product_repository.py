"""Data access for products."""

from __future__ import annotations

from typing import Protocol

from sqlalchemy import func, select

from app.models import Product
from app.repositories.base import SqlAlchemyRepository


class ProductRepository(Protocol):
    """Interface for products data access."""

    def get(self, entity_id: int) -> Product | None:
        """Return the product with this ID, or None."""
        ...

    def add(self, entity: Product) -> Product:
        """Stage a new product."""
        ...

    def list_active(self) -> list[Product]:
        """Return active products in name order (for dropdowns)."""
        ...

    def list_all(self) -> list[Product]:
        """Return every product, active or not, in name order (admin)."""
        ...

    def get_by_name(self, name: str) -> Product | None:
        """Return the product with this name, ignoring case, or None."""
        ...


class SqlAlchemyProductRepository(SqlAlchemyRepository[Product]):
    """``ProductRepository`` backed by SQLAlchemy."""

    model = Product

    def list_active(self) -> list[Product]:
        """Active products, A to Z."""
        statement = select(Product).where(Product.is_active).order_by(Product.name)
        return list(self._session.scalars(statement))

    def list_all(self) -> list[Product]:
        """Every product, A to Z."""
        return list(self._session.scalars(select(Product).order_by(Product.name)))

    def get_by_name(self, name: str) -> Product | None:
        """Case-insensitive match, so "case portal" clashes with "Case Portal"."""
        statement = select(Product).where(func.lower(Product.name) == name.lower())
        return self._session.scalars(statement).first()

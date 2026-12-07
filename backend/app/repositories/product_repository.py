"""Data access for products."""

from __future__ import annotations

from typing import Protocol

from sqlalchemy import func, select

from app.models import Product
from app.repositories.base import SqlAlchemyRepository


class ProductRepository(Protocol):
    def get(self, entity_id: int) -> Product | None: ...

    def add(self, entity: Product) -> Product: ...

    def list_active(self) -> list[Product]: ...

    def list_all(self) -> list[Product]: ...

    def get_by_name(self, name: str) -> Product | None: ...


class SqlAlchemyProductRepository(SqlAlchemyRepository[Product]):
    model = Product

    def list_active(self) -> list[Product]:
        statement = select(Product).where(Product.is_active).order_by(Product.name)
        return list(self._session.scalars(statement))

    def list_all(self) -> list[Product]:
        return list(self._session.scalars(select(Product).order_by(Product.name)))

    def get_by_name(self, name: str) -> Product | None:
        """Case-insensitive match, so "case portal" clashes with "Case Portal"."""
        statement = select(Product).where(func.lower(Product.name) == name.lower())
        return self._session.scalars(statement).first()

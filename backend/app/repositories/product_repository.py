"""Data access for products.

Phase 2 only needs to create rows (for the seed). Later phases add the queries
their services need to the protocol and the class.
"""

from __future__ import annotations

from typing import Protocol

from app.models import Product
from app.repositories.base import SqlAlchemyRepository


class ProductRepository(Protocol):
    """Interface for products data access."""

    def get(self, entity_id: int) -> Product | None:
        """Return the row with this ID, or None."""
        ...

    def add(self, entity: Product) -> Product:
        """Stage a new row."""
        ...


class SqlAlchemyProductRepository(SqlAlchemyRepository[Product]):
    """``ProductRepository`` backed by SQLAlchemy."""

    model = Product

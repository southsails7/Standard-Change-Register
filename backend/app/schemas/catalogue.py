"""Schemas for the read-only product and catalogue lists (form dropdowns)."""

from __future__ import annotations

from app.schemas.base import ResponseSchema
from app.schemas.common import ProductSummary, StandardChangeSummary


class ProductResponse(ProductSummary):
    """An active product, as shown in the "Product" dropdown."""

    description: str | None


class StandardChangeResponse(StandardChangeSummary):
    """An active catalogue entry, as shown in the "Type of change" options."""

    description: str | None


class ProductListResponse(ResponseSchema):
    """Body of ``GET /api/products``."""

    items: list[ProductResponse]


class StandardChangeListResponse(ResponseSchema):
    """Body of ``GET /api/standard-changes``."""

    items: list[StandardChangeResponse]

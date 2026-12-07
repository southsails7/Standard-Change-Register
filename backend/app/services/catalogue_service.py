"""Read access to products and the standard change catalogue.

Phase 3 needs only the active lists for the "Raise a change" form; Phase 5
adds the admin create, update and deactivate rules (US7) to this service.
"""

from __future__ import annotations

from app.models import Product, StandardChange
from app.repositories.product_repository import ProductRepository
from app.repositories.standard_change_repository import StandardChangeRepository


class CatalogueService:
    """Lists the products and catalogue entries engineers can choose from."""

    def __init__(
        self,
        products: ProductRepository,
        standard_changes: StandardChangeRepository,
    ) -> None:
        self._products = products
        self._standard_changes = standard_changes

    def active_products(self) -> list[Product]:
        """Products that can receive new requests (rule 9)."""
        return self._products.list_active()

    def active_standard_changes(self) -> list[StandardChange]:
        """Catalogue entries that can still be matched (rule 9)."""
        return self._standard_changes.list_active()

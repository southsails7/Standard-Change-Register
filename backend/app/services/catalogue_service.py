"""Products and the standard change catalogue (US7, rules 8 and 9).

Everyone can list active items; admins manage all of them. Nothing is
hard-deleted: deactivating hides an item from new requests and risk matching.
"""

from __future__ import annotations

import logging
from typing import ClassVar, Protocol

from app.auth.identity import AuthenticatedUser
from app.exceptions import ConflictError, DuplicateError
from app.models import Product, StandardChange
from app.models.enums import AuditAction
from app.repositories.base import UnitOfWork
from app.repositories.product_repository import ProductRepository
from app.repositories.standard_change_repository import StandardChangeRepository
from app.schemas.base import UpdateSchema
from app.schemas.catalogue import (
    ProductCreate,
    ProductUpdate,
    StandardChangeCreate,
    StandardChangeUpdate,
)
from app.services.audit_service import AuditService
from app.services.lookups import require_found
from app.services.references import save_with_next_number, standard_change_code

logger = logging.getLogger(__name__)


class CatalogueItem(Protocol):
    """What ``Product`` and ``StandardChange`` share for admin editing."""

    EDITABLE_FIELDS: ClassVar[tuple[str, ...]]
    UPDATED: ClassVar[AuditAction]
    DEACTIVATED: ClassVar[AuditAction]
    REACTIVATED: ClassVar[AuditAction]
    is_active: bool

    def audit_identity(self) -> dict[str, object]: ...


class CatalogueService:

    def __init__(
        self,
        products: ProductRepository,
        standard_changes: StandardChangeRepository,
        audit: AuditService,
        unit_of_work: UnitOfWork,
    ) -> None:
        self._products = products
        self._standard_changes = standard_changes
        self._audit = audit
        self._uow = unit_of_work

    def active_products(self) -> list[Product]:
        return self._products.list_active()

    def active_standard_changes(self) -> list[StandardChange]:
        return self._standard_changes.list_active()

    def all_products(self) -> list[Product]:
        return self._products.list_all()

    def create_product(self, actor: AuthenticatedUser, data: ProductCreate) -> Product:
        """Names are unique ignoring case. The check gives a friendly 409; the
        database index catches two requests adding the same name at once."""
        self._require_unique_name(data.name)
        try:
            product = self._products.add(
                Product(name=data.name, description=data.description, is_active=True)
            )
            self._audit.record(
                AuditAction.PRODUCT_CREATED, actor.id, details={"product": product.name}
            )
            self._uow.commit()
        except DuplicateError as error:
            raise _name_taken(data.name) from error
        logger.info("Product %r created by user %s", product.name, actor.id)
        return product

    def update_product(
        self, actor: AuthenticatedUser, product_id: int, data: ProductUpdate
    ) -> Product:
        product = require_found(self._products.get(product_id), "Product")
        if "name" in data.model_fields_set and data.name is not None:
            self._require_unique_name(data.name, ignore_id=product.id)
        try:
            self._apply(actor, product, data)
        except DuplicateError as error:
            raise _name_taken(data.name or product.name) from error
        return product

    def all_standard_changes(self) -> list[StandardChange]:
        return self._standard_changes.list_all()

    def create_standard_change(
        self, actor: AuthenticatedUser, data: StandardChangeCreate
    ) -> StandardChange:
        """Codes are generated (SC-008, ...) and never reused."""
        entry = save_with_next_number(
            self._standard_changes.highest_code_number,
            lambda number: self._standard_changes.add(
                StandardChange(
                    code=standard_change_code(number),
                    title=data.title,
                    description=data.description,
                    is_active=True,
                    created_by=actor.id,
                )
            ),
        )
        self._audit.record(
            AuditAction.SC_CREATED,
            actor.id,
            details={"code": entry.code, "title": entry.title},
        )
        self._uow.commit()
        logger.info("Standard change %s created by user %s", entry.code, actor.id)
        return entry

    def update_standard_change(
        self, actor: AuthenticatedUser, entry_id: int, data: StandardChangeUpdate
    ) -> StandardChange:
        entry = require_found(self._standard_changes.get(entry_id), "Standard change")
        self._apply(actor, entry, data)
        return entry

    def _apply(
        self, actor: AuthenticatedUser, item: CatalogueItem, data: UpdateSchema
    ) -> None:
        """Apply a PATCH and audit it: field edits as *updated*, and a change
        to ``is_active`` as *deactivated* or *reactivated*."""
        changed = [
            name
            for name in item.EDITABLE_FIELDS
            if name in data.model_fields_set
            and getattr(data, name) != getattr(item, name)
        ]
        for name in changed:
            setattr(item, name, getattr(data, name))
        new_active = getattr(data, "is_active", None)
        toggled = "is_active" in data.model_fields_set and new_active != item.is_active
        if toggled:
            item.is_active = bool(new_active)
        if not changed and not toggled:
            return
        if changed:
            self._audit.record(
                item.UPDATED,
                actor.id,
                details={**item.audit_identity(), "changed": changed},
            )
        if toggled:
            action = item.REACTIVATED if item.is_active else item.DEACTIVATED
            self._audit.record(action, actor.id, details=item.audit_identity())
        self._uow.commit()
        logger.info("%r updated by user %s: %s", item, actor.id, changed or "status")

    def _require_unique_name(self, name: str, ignore_id: int | None = None) -> None:
        existing = self._products.get_by_name(name)
        if existing is not None and existing.id != ignore_id:
            raise _name_taken(existing.name)


def _name_taken(name: str) -> ConflictError:
    return ConflictError(f"A product called {name} already exists.")

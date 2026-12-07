"""Products and the standard change catalogue (US7, rules 8 and 9).

Anyone signed in can list the *active* items (for the "Raise a change" form
and the read-only catalogue page). Admins can list everything, create, edit,
deactivate and reactivate. Nothing is ever hard-deleted: deactivating sets
``is_active = false``, which removes the item from dropdowns and from risk
matching while keeping it on existing requests and in the audit trail.
"""

from __future__ import annotations

import logging
from typing import TypeVar

from app.auth.identity import AuthenticatedUser
from app.exceptions import ConflictError, NotFoundError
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
from app.services.references import standard_change_code

logger = logging.getLogger(__name__)

EntityT = TypeVar("EntityT", Product, StandardChange)


class CatalogueService:
    """Lists, creates and maintains products and catalogue entries."""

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

    # --- everyone: active items ----------------------------------------------
    def active_products(self) -> list[Product]:
        """Products that can receive new requests (rule 9)."""
        return self._products.list_active()

    def active_standard_changes(self) -> list[StandardChange]:
        """Catalogue entries that can still be matched (rule 9)."""
        return self._standard_changes.list_active()

    # --- admin: products -----------------------------------------------------
    def all_products(self) -> list[Product]:
        """Every product, including inactive ones, A to Z."""
        return self._products.list_all()

    def create_product(self, actor: AuthenticatedUser, data: ProductCreate) -> Product:
        """Add a product (audited as ``PRODUCT_CREATED``).

        Raises:
            ConflictError: a product with this name already exists (any case).
        """
        self._require_unique_name(data.name)
        product = self._products.add(
            Product(name=data.name, description=data.description, is_active=True)
        )
        self._audit.record(
            AuditAction.PRODUCT_CREATED, actor.id, details={"product": product.name}
        )
        self._uow.commit()
        logger.info("Product %r created by user %s", product.name, actor.id)
        return product

    def update_product(
        self, actor: AuthenticatedUser, product_id: int, data: ProductUpdate
    ) -> Product:
        """Edit, deactivate or reactivate a product.

        Raises:
            NotFoundError: no such product.
            ConflictError: the new name is already used by another product.
        """
        product = self._products.get(product_id)
        if product is None:
            raise NotFoundError("Product not found.")
        if "name" in data.model_fields_set and data.name is not None:
            self._require_unique_name(data.name, ignore_id=product.id)
        self._apply(
            actor,
            product,
            data,
            fields=("name", "description"),
            identity=lambda: {"product": product.name},
            actions=(
                AuditAction.PRODUCT_UPDATED,
                AuditAction.PRODUCT_DEACTIVATED,
                AuditAction.PRODUCT_REACTIVATED,
            ),
        )
        return product

    # --- admin: standard changes ---------------------------------------------
    def all_standard_changes(self) -> list[StandardChange]:
        """Every catalogue entry, including inactive ones, in code order."""
        return self._standard_changes.list_all()

    def create_standard_change(
        self, actor: AuthenticatedUser, data: StandardChangeCreate
    ) -> StandardChange:
        """Add a catalogue entry with the next system-generated code
        (``SC-008`` ...), audited as ``SC_CREATED``. Codes are never reused,
        because entries are never deleted, and the column is UNIQUE."""
        code = standard_change_code(self._standard_changes.highest_code_number() + 1)
        entry = self._standard_changes.add(
            StandardChange(
                code=code,
                title=data.title,
                description=data.description,
                is_active=True,
                created_by=actor.id,
            )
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
        """Edit, deactivate or reactivate a catalogue entry. A deactivated
        entry is no longer offered or matched (rule 9).

        Raises:
            NotFoundError: no such entry.
        """
        entry = self._standard_changes.get(entry_id)
        if entry is None:
            raise NotFoundError("Standard change not found.")
        self._apply(
            actor,
            entry,
            data,
            fields=("title", "description"),
            identity=lambda: {"code": entry.code},
            actions=(
                AuditAction.SC_UPDATED,
                AuditAction.SC_DEACTIVATED,
                AuditAction.SC_REACTIVATED,
            ),
        )
        return entry

    # --- helpers -------------------------------------------------------------
    def _apply(
        self,
        actor: AuthenticatedUser,
        entity: EntityT,
        data: UpdateSchema,
        fields: tuple[str, ...],
        identity,
        actions: tuple[AuditAction, AuditAction, AuditAction],
    ) -> None:
        """Apply a PATCH to a product or catalogue entry and audit it.

        Field edits are audited as *updated* (with the changed field names);
        a change to ``is_active`` is audited separately as *deactivated* or
        *reactivated*. If nothing actually changes, nothing is written.

        Args:
            identity: Returns the details that name the item in the audit row.
            actions: The (updated, deactivated, reactivated) audit actions.
        """
        updated, deactivated, reactivated = actions
        changed = [
            name
            for name in fields
            if name in data.model_fields_set
            and getattr(data, name) != getattr(entity, name)
        ]
        for name in changed:
            setattr(entity, name, getattr(data, name))
        new_active = getattr(data, "is_active", None)
        toggled = (
            "is_active" in data.model_fields_set and new_active != entity.is_active
        )
        if toggled:
            entity.is_active = bool(new_active)
        if not changed and not toggled:
            return
        if changed:
            self._audit.record(
                updated, actor.id, details={**identity(), "changed": changed}
            )
        if toggled:
            self._audit.record(
                reactivated if entity.is_active else deactivated,
                actor.id,
                details=identity(),
            )
        self._uow.commit()
        logger.info("%r updated by user %s: %s", entity, actor.id, changed or "status")

    def _require_unique_name(self, name: str, ignore_id: int | None = None) -> None:
        """Product names are unique, ignoring case (US7: duplicates are 409)."""
        existing = self._products.get_by_name(name)
        if existing is not None and existing.id != ignore_id:
            raise ConflictError(f"A product called {existing.name} already exists.")

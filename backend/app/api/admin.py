"""Admin management of products and the standard change catalogue (US7).

Admins only. There are no DELETE routes: ``PATCH`` with
``{"is_active": false}`` deactivates (soft delete, rule 8).
"""

from __future__ import annotations

from flask import Blueprint

from app.api.responses import json_response
from app.api.validation import parse_body
from app.auth.decorators import current_actor, role_required
from app.container import get_services
from app.models.enums import Role
from app.schemas.catalogue import (
    AdminProductListResponse,
    AdminProductResponse,
    AdminStandardChangeListResponse,
    AdminStandardChangeResponse,
    ProductCreate,
    ProductUpdate,
    StandardChangeCreate,
    StandardChangeUpdate,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

admins_only = role_required(Role.ADMIN)


@admin_bp.get("/products")
@admins_only
def list_products():
    """Every product, active or not, A to Z."""
    products = get_services().catalogue.all_products()
    return json_response(
        AdminProductListResponse(
            items=[AdminProductResponse.model_validate(item) for item in products]
        )
    )


@admin_bp.post("/products")
@admins_only
def create_product():
    """Add a product (201); 409 if the name is taken."""
    body = parse_body(ProductCreate)
    product = get_services().catalogue.create_product(current_actor(), body)
    return json_response(AdminProductResponse.model_validate(product), 201)


@admin_bp.patch("/products/<int:product_id>")
@admins_only
def update_product(product_id: int):
    """Edit, deactivate or reactivate a product."""
    body = parse_body(ProductUpdate)
    product = get_services().catalogue.update_product(current_actor(), product_id, body)
    return json_response(AdminProductResponse.model_validate(product))


@admin_bp.get("/standard-changes")
@admins_only
def list_standard_changes():
    """Every catalogue entry, active or not, in code order."""
    entries = get_services().catalogue.all_standard_changes()
    return json_response(
        AdminStandardChangeListResponse(
            items=[AdminStandardChangeResponse.model_validate(item) for item in entries]
        )
    )


@admin_bp.post("/standard-changes")
@admins_only
def create_standard_change():
    """Add a catalogue entry with the next SC code (201)."""
    body = parse_body(StandardChangeCreate)
    entry = get_services().catalogue.create_standard_change(current_actor(), body)
    return json_response(AdminStandardChangeResponse.model_validate(entry), 201)


@admin_bp.patch("/standard-changes/<int:entry_id>")
@admins_only
def update_standard_change(entry_id: int):
    """Edit, deactivate or reactivate a catalogue entry."""
    body = parse_body(StandardChangeUpdate)
    entry = get_services().catalogue.update_standard_change(
        current_actor(), entry_id, body
    )
    return json_response(AdminStandardChangeResponse.model_validate(entry))

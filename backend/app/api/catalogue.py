"""Read-only lists of active products and standard changes (form dropdowns)."""

from __future__ import annotations

from flask import Blueprint

from app.api.responses import json_response
from app.auth.decorators import login_required
from app.container import get_services
from app.schemas.catalogue import (
    ProductListResponse,
    ProductResponse,
    StandardChangeListResponse,
    StandardChangeResponse,
)

catalogue_bp = Blueprint("catalogue", __name__)


@catalogue_bp.get("/products")
@login_required
def list_products():
    """Active products, A to Z."""
    products = get_services().catalogue.active_products()
    return json_response(
        ProductListResponse(
            items=[ProductResponse.model_validate(item) for item in products]
        )
    )


@catalogue_bp.get("/standard-changes")
@login_required
def list_standard_changes():
    """Active catalogue entries, SC-001 first."""
    entries = get_services().catalogue.active_standard_changes()
    return json_response(
        StandardChangeListResponse(
            items=[StandardChangeResponse.model_validate(item) for item in entries]
        )
    )

"""The audit log screen and its CSV export (US9). Admins only, read-only:
there are no update or delete routes."""

from __future__ import annotations

from flask import Blueprint, Response

from app.api.responses import json_response
from app.api.validation import parse_query
from app.auth.decorators import current_actor, role_required
from app.container import get_services
from app.models.enums import Role
from app.schemas.audit import AuditEntryResponse, AuditFilterQuery, AuditPageQuery
from app.schemas.common import PageResponse

audit_bp = Blueprint("audit", __name__, url_prefix="/audit")

admins_only = role_required(Role.ADMIN)


@audit_bp.get("")
@admins_only
def list_audit_entries():
    """Newest first, paged and filtered."""
    query = parse_query(AuditPageQuery)
    page = get_services().audit_log.search(query.to_search(), query.to_page_request())
    return json_response(
        PageResponse[AuditEntryResponse].from_page(
            page, AuditEntryResponse.model_validate
        )
    )


@audit_bp.get("/export.csv")
@admins_only
def export_audit_csv():
    """Every matching entry as a CSV download (the export is audited)."""
    query = parse_query(AuditFilterQuery)
    export = get_services().audit_log.export_csv(current_actor(), query.to_search())
    return Response(
        export.content,
        mimetype="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{export.filename}"',
            "Cache-Control": "no-store",
        },
    )

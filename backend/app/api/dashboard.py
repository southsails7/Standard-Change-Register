"""Dashboard counts (US4): how many requests are in each status."""

from __future__ import annotations

from flask import Blueprint

from app.api.responses import json_response
from app.auth.decorators import current_actor, login_required
from app.container import get_services
from app.schemas.change_requests import DashboardCountsResponse

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.get("/counts")
@login_required
def status_counts():
    """Counts per status, scoped like the list (engineers: their own)."""
    counts = get_services().change_requests.counts_for(current_actor())
    return json_response(
        DashboardCountsResponse(counts=counts, total=sum(counts.values()))
    )

"""Change request endpoints (US2–US4). Each route parses input, calls one
service method and returns the response; the rules live in the service."""

from __future__ import annotations

from flask import Blueprint

from app.api.responses import json_response
from app.api.validation import parse_body, parse_query
from app.auth.decorators import current_actor, login_required, role_required
from app.container import get_services
from app.models.enums import Role
from app.schemas.change_requests import (
    ChangeRequestCreate,
    ChangeRequestDetailResponse,
    ChangeRequestQuery,
    ChangeRequestResponse,
    ChangeRequestUpdate,
    ReviewResponse,
)
from app.schemas.common import PageResponse
from app.services.change_request_service import ChangeRequestDetail

change_requests_bp = Blueprint(
    "change_requests", __name__, url_prefix="/change-requests"
)

#: Engineers and reviewers raise and progress requests (D32); admins do not.
requesters_only = role_required(Role.ENGINEER, Role.REVIEWER)


def detail_response(detail: ChangeRequestDetail, status: int = 200):
    """Serialise a request with its reviews and the allowed actions."""
    body = ChangeRequestDetailResponse(
        **ChangeRequestResponse.model_validate(detail.change).model_dump(),
        reviews=[ReviewResponse.model_validate(review) for review in detail.reviews],
        actions=detail.actions,
    )
    return json_response(body, status)


@change_requests_bp.get("")
@login_required
def list_change_requests():
    """Newest first, filtered; engineers see their own, others see all."""
    query = parse_query(ChangeRequestQuery)
    page = get_services().change_requests.list_for(
        current_actor(), query.to_page_request(), query.to_filters()
    )
    return json_response(
        PageResponse[ChangeRequestResponse].from_page(
            page, ChangeRequestResponse.model_validate
        )
    )


@change_requests_bp.post("")
@requesters_only
def create_change_request():
    """Save a new draft (201 Created)."""
    body = parse_body(ChangeRequestCreate)
    detail = get_services().change_requests.create(current_actor(), body)
    return detail_response(detail, status=201)


@change_requests_bp.get("/<int:change_id>")
@login_required
def get_change_request(change_id: int):
    """One request with its reviews (engineers: own requests only)."""
    detail = get_services().change_requests.get_for(current_actor(), change_id)
    return detail_response(detail)


@change_requests_bp.patch("/<int:change_id>")
@requesters_only
def update_change_request(change_id: int):
    """Edit a draft or rejected request (owner only)."""
    body = parse_body(ChangeRequestUpdate)
    detail = get_services().change_requests.update(current_actor(), change_id, body)
    return detail_response(detail)


@change_requests_bp.post("/<int:change_id>/submit")
@requesters_only
def submit_change_request(change_id: int):
    """Submit and classify: auto-approved or sent for review (owner only)."""
    detail = get_services().change_requests.submit(current_actor(), change_id)
    return detail_response(detail)


@change_requests_bp.post("/<int:change_id>/implement")
@requesters_only
def implement_change_request(change_id: int):
    """Mark an approved or auto-approved request as implemented (owner only)."""
    detail = get_services().change_requests.implement(current_actor(), change_id)
    return detail_response(detail)

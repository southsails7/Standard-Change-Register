"""Review queue and decision endpoints (US5, US6). Reviewers only."""

from __future__ import annotations

from flask import Blueprint

from app.api.change_requests import detail_response
from app.api.responses import json_response
from app.api.validation import parse_body, parse_query
from app.auth.decorators import current_actor, role_required
from app.container import get_services
from app.models.enums import Role
from app.schemas.change_requests import ChangeRequestResponse
from app.schemas.common import PageQuery, PageResponse
from app.schemas.reviews import QueueItemResponse, ReviewCreate
from app.services.review_service import QueueItem

reviews_bp = Blueprint("reviews", __name__)

reviewers_only = role_required(Role.REVIEWER)


def queue_item_response(item: QueueItem) -> QueueItemResponse:
    """A queue row: the request plus days waiting and whether you may decide."""
    return QueueItemResponse(
        **ChangeRequestResponse.model_validate(item.change).model_dump(),
        days_waiting=item.days_waiting,
        can_review=item.can_review,
    )


@reviews_bp.get("/reviews/queue")
@reviewers_only
def review_queue():
    """Requests pending review, oldest first (US5)."""
    query = parse_query(PageQuery)
    page = get_services().reviews.queue(current_actor(), query.to_page_request())
    return json_response(
        PageResponse[QueueItemResponse](
            items=[queue_item_response(item) for item in page.items],
            total=page.total,
            page=page.page,
            page_size=page.page_size,
            pages=page.pages,
        )
    )


@reviews_bp.post("/change-requests/<int:change_id>/reviews")
@reviewers_only
def decide_change_request(change_id: int):
    """Approve or reject a pending request (US6); returns the updated request
    with its reviews (201 Created: a review was recorded)."""
    body = parse_body(ReviewCreate)
    services = get_services()
    actor = current_actor()
    services.reviews.decide(actor, change_id, body)
    return detail_response(services.change_requests.get_for(actor, change_id), 201)

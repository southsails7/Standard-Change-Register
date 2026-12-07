"""Schemas for change request endpoints (US2, US3, US4).

Shape and length rules live here. Rules that need the database or the clock
(the product is active, the planned date is not in the past) are checked by
``ChangeRequestService`` and reported in the same 422 format.
"""

from __future__ import annotations

from datetime import date, datetime

from pydantic import Field, ValidationInfo, field_validator

from app.models.enums import ChangeStatus, ReviewDecision, RiskLevel
from app.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.repositories.change_request_repository import ChangeRequestFilters
from app.schemas.common import (
    PageQuery,
    ProductSummary,
    StandardChangeSummary,
    UserSummary,
)

TITLE_MIN, TITLE_MAX = 5, 120
DESCRIPTION_MIN, DESCRIPTION_MAX = 10, 2000

# Each field's ``title`` becomes its label in error messages ("Title must ...").


class ChangeRequestCreate(RequestSchema):
    """Body of ``POST /api/change-requests``.

    ``standard_change_id`` is the matching catalogue entry, or null for
    "Something else" (which will need a security review).
    """

    product_id: int = Field(gt=0, title="Product")
    title: str = Field(min_length=TITLE_MIN, max_length=TITLE_MAX, title="Title")
    description: str = Field(
        min_length=DESCRIPTION_MIN, max_length=DESCRIPTION_MAX, title="Description"
    )
    planned_date: date = Field(title="Planned date")
    standard_change_id: int | None = Field(default=None, gt=0, title="Type of change")


class ChangeRequestUpdate(UpdateSchema):
    """Body of ``PATCH /api/change-requests/<id>``: send only what changes.

    Sending ``"standard_change_id": null`` switches to "Something else";
    leaving the field out keeps the current choice.
    """

    product_id: int | None = Field(default=None, gt=0, title="Product")
    title: str | None = Field(
        default=None, min_length=TITLE_MIN, max_length=TITLE_MAX, title="Title"
    )
    description: str | None = Field(
        default=None,
        min_length=DESCRIPTION_MIN,
        max_length=DESCRIPTION_MAX,
        title="Description",
    )
    planned_date: date | None = Field(default=None, title="Planned date")
    standard_change_id: int | None = Field(default=None, gt=0, title="Type of change")

    NOT_NULL = ("product_id", "title", "description", "planned_date")


class ChangeRequestQuery(PageQuery):
    """Query string of ``GET /api/change-requests``: paging plus filters,
    combined with AND (US4, US8). Empty values mean "no filter"."""

    q: str | None = Field(default=None, max_length=100, title="Search")
    status: ChangeStatus | None = Field(default=None, title="Status")
    product_id: int | None = Field(default=None, gt=0, title="Product")
    planned_from: date | None = Field(default=None, title="Planned from")
    planned_to: date | None = Field(default=None, title="Planned to")

    @field_validator("planned_to")
    @classmethod
    def range_in_order(cls, value: date | None, info: ValidationInfo) -> date | None:
        """The end of the date range cannot be before its start."""
        start = info.data.get("planned_from")
        if value is not None and start is not None and value < start:
            raise ValueError("Planned to must be the same as or after planned from")
        return value

    def to_filters(self) -> ChangeRequestFilters:
        """Convert to the type the repository understands."""
        return ChangeRequestFilters(
            q=self.q or None,
            status=self.status,
            product_id=self.product_id,
            planned_from=self.planned_from,
            planned_to=self.planned_to,
        )


class DashboardCountsResponse(ResponseSchema):
    """Body of ``GET /api/dashboard/counts``: requests per status (every
    stored status is present, with 0 where there are none)."""

    counts: dict[ChangeStatus, int]
    total: int


class ReviewResponse(ResponseSchema):
    """A reviewer's decision, shown on the request's detail page."""

    id: int
    decision: ReviewDecision
    comment: str | None
    decided_at: datetime
    reviewer: UserSummary


class ChangeRequestResponse(ResponseSchema):
    """A change request as shown in lists."""

    id: int
    reference: str
    title: str
    description: str
    status: ChangeStatus
    risk_level: RiskLevel | None
    planned_date: date
    created_at: datetime
    updated_at: datetime
    product: ProductSummary
    requester: UserSummary
    standard_change: StandardChangeSummary | None


class ChangeRequestDetailResponse(ChangeRequestResponse):
    """A single change request with its reviews and the actions the signed-in
    user may take (so the UI never has to repeat the workflow rules)."""

    reviews: list[ReviewResponse]
    actions: list[str]

"""Schemas for the audit log screen and CSV export (US9)."""

from __future__ import annotations

import json
from datetime import date, datetime
from typing import Any

from pydantic import Field, ValidationInfo, field_validator

from app.models.enums import AuditAction
from app.schemas.base import RequestSchema, ResponseSchema
from app.schemas.common import PageQuery, UserSummary
from app.services.audit_log_service import AuditSearch


class AuditFilterQuery(RequestSchema):
    """``?q=&action=&from=&to=`` shared by the list and the CSV export.

    ``from`` and ``to`` are UK calendar dates (inclusive). They are Python
    keywords, so the fields use aliases.
    """

    q: str | None = Field(default=None, max_length=100, title="Search")
    action: AuditAction | None = Field(default=None, title="Action")
    date_from: date | None = Field(default=None, alias="from", title="From")
    date_to: date | None = Field(default=None, alias="to", title="To")

    @field_validator("date_to")
    @classmethod
    def range_in_order(cls, value: date | None, info: ValidationInfo) -> date | None:
        """The end of the date range cannot be before its start."""
        start = info.data.get("date_from")
        if value is not None and start is not None and value < start:
            raise ValueError("To must be the same as or after from")
        return value

    def to_search(self) -> AuditSearch:
        """Convert to the type the service understands."""
        return AuditSearch(
            q=self.q or None,
            action=self.action,
            date_from=self.date_from,
            date_to=self.date_to,
        )


class AuditPageQuery(AuditFilterQuery, PageQuery):
    """The list's query string: the filters plus ``page`` and ``page_size``."""


class ChangeRequestRef(ResponseSchema):
    """The change request an entry is about."""

    id: int
    reference: str


class AuditEntryResponse(ResponseSchema):
    """One audit log row. ``details`` is stored as JSON text and returned as
    an object."""

    id: int
    created_at: datetime
    action: str
    user: UserSummary
    change_request: ChangeRequestRef | None
    details: dict[str, Any] | None

    @field_validator("details", mode="before")
    @classmethod
    def parse_details(cls, value: object) -> object:
        """Stored as JSON text; return it as an object."""
        return json.loads(value) if isinstance(value, str) else value

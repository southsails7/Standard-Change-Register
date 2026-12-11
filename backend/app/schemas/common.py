"""Schemas shared by several endpoints: pagination and small summaries."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any, Callable, Generic, TypeVar

from pydantic import Field

from app.repositories.pagination import Page, PageRequest
from app.schemas.base import RequestSchema, ResponseSchema

ItemT = TypeVar("ItemT")

MAX_PAGE_SIZE = 100


class PageQuery(RequestSchema):
    """``?page=&page_size=`` on every paginated list."""

    page: int = Field(default=1, ge=1, title="Page")
    page_size: int = Field(default=20, ge=1, le=MAX_PAGE_SIZE, title="Page size")

    def to_page_request(self) -> PageRequest:
        return PageRequest(page=self.page, page_size=self.page_size)


class PageResponse(ResponseSchema, Generic[ItemT]):
    """One page of results with the totals for a pager."""

    items: list[ItemT]
    total: int
    page: int
    page_size: int
    pages: int

    @classmethod
    def from_page(
        cls, page: Page[Any], convert: Callable[[Any], ItemT]
    ) -> PageResponse[ItemT]:
        """Build the response, converting each item with ``convert`` (usually
        a schema's ``model_validate``)."""
        return cls(
            items=[convert(item) for item in page.items],
            total=page.total,
            page=page.page,
            page_size=page.page_size,
            pages=page.pages,
        )


class ItemsResponse(ResponseSchema, Generic[ItemT]):
    """A whole list, unpaged: ``{"items": [...]}``."""

    items: list[ItemT]

    @classmethod
    def from_items(
        cls, items: Iterable[Any], convert: Callable[[Any], ItemT]
    ) -> ItemsResponse[ItemT]:
        """Build the response, converting each item with ``convert``."""
        return cls(items=[convert(item) for item in items])


class UserSummary(ResponseSchema):
    """A user's ID and name, e.g. the requester of a change."""

    id: int
    name: str


class ProductSummary(ResponseSchema):
    id: int
    name: str


class StandardChangeSummary(ResponseSchema):
    """A catalogue entry's ID, code and title."""

    id: int
    code: str
    title: str

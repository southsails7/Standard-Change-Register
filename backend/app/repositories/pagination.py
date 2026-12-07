"""Pagination shared by every paged list."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable, Generic, TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

T = TypeVar("T")
U = TypeVar("U")


@dataclass(frozen=True)
class PageRequest:
    """Pages are numbered from 1."""

    page: int = 1
    page_size: int = 20

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


@dataclass(frozen=True)
class Page(Generic[T]):
    """One page of results plus the totals the UI needs for its pager."""

    items: list[T]
    total: int
    page: int
    page_size: int

    @property
    def pages(self) -> int:
        """At least 1, so an empty list still has a first page."""
        return max(1, math.ceil(self.total / self.page_size))

    def map(self, convert: Callable[[T], U]) -> Page[U]:
        """The same page with each item converted."""
        return Page(
            [convert(item) for item in self.items],
            self.total,
            self.page,
            self.page_size,
        )


def paginate(
    session: Session, statement: Select[Any], request: PageRequest
) -> Page[Any]:
    count_statement = select(func.count()).select_from(
        statement.order_by(None).subquery()
    )
    total = session.scalar(count_statement) or 0
    items = list(
        session.scalars(statement.limit(request.page_size).offset(request.offset))
    )
    return Page(
        items=items, total=total, page=request.page, page_size=request.page_size
    )


def escape_like(text: str) -> str:
    """Escape LIKE wildcards so a search for "50%" matches the text "50%".

    Use with ``.like(pattern, escape="\\")``.
    """
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

"""Shared pagination types and helpers, used by every paginated list."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Generic, TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

T = TypeVar("T")


@dataclass(frozen=True)
class PageRequest:
    """Which page of results to return (pages are numbered from 1)."""

    page: int = 1
    page_size: int = 20

    @property
    def offset(self) -> int:
        """Number of rows to skip."""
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
        """Total number of pages (at least 1, so an empty list has page 1)."""
        return max(1, math.ceil(self.total / self.page_size))


def paginate(
    session: Session, statement: Select[Any], request: PageRequest
) -> Page[Any]:
    """Run ``statement`` for one page and count all matching rows."""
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

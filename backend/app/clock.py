"""Time source, injected into services so tests can control "now"."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Protocol
from zoneinfo import ZoneInfo

#: Business dates (such as ``planned_date``) use UK local time.
LONDON = ZoneInfo("Europe/London")


class Clock(Protocol):
    def now(self) -> datetime: ...

    def today(self) -> date: ...


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(timezone.utc)

    def today(self) -> date:
        return self.now().astimezone(LONDON).date()


def utc_now() -> datetime:
    """Default for ``created_at`` columns: the current UTC time."""
    return datetime.now(timezone.utc)

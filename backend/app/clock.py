"""Time source, injected into services so tests can control "now"."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Protocol
from zoneinfo import ZoneInfo

#: Business dates (such as ``planned_date``) use UK local time.
LONDON = ZoneInfo("Europe/London")


class Clock(Protocol):
    """Interface for anything that can tell the time."""

    def now(self) -> datetime:
        """Return the current time as a timezone-aware UTC datetime."""
        ...

    def today(self) -> date:
        """Return today's date in Europe/London."""
        ...


class SystemClock:
    """The real clock."""

    def now(self) -> datetime:
        """Return the current UTC time."""
        return datetime.now(timezone.utc)

    def today(self) -> date:
        """Return today's date in Europe/London."""
        return self.now().astimezone(LONDON).date()


def utc_now() -> datetime:
    """Default for ``created_at`` columns: the current UTC time."""
    return datetime.now(timezone.utc)

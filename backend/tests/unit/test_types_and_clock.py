"""Unit tests for the UTC column type and the system clock."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.clock import LONDON, SystemClock
from app.models.types import UTCDateTime


def test_bind_converts_aware_datetime_to_naive_utc() -> None:
    bst = timezone(timedelta(hours=1))
    value = datetime(2026, 6, 1, 13, 0, tzinfo=bst)

    assert UTCDateTime().process_bind_param(value, None) == datetime(2026, 6, 1, 12, 0)


def test_bind_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        UTCDateTime().process_bind_param(datetime(2026, 6, 1), None)


def test_none_passes_through_both_ways() -> None:
    assert UTCDateTime().process_bind_param(None, None) is None
    assert UTCDateTime().process_result_value(None, None) is None


def test_result_is_marked_as_utc() -> None:
    result = UTCDateTime().process_result_value(datetime(2026, 6, 1, 12), None)

    assert result == datetime(2026, 6, 1, 12, tzinfo=timezone.utc)


def test_system_clock_is_utc_and_today_is_london_date() -> None:
    clock = SystemClock()

    assert clock.now().tzinfo == timezone.utc
    assert clock.today() == datetime.now(LONDON).date()

"""System-generated identifiers shown to users (CR-0001, SC-001)."""

from __future__ import annotations

import logging
from typing import Callable, TypeVar

from app.exceptions import DuplicateError

logger = logging.getLogger(__name__)

CHANGE_REQUEST_PREFIX = "CR-"
STANDARD_CHANGE_PREFIX = "SC-"

NUMBERING_ATTEMPTS = 3

SavedT = TypeVar("SavedT")


def change_request_reference(number: int) -> str:
    """Format a change request number, e.g. 7 → ``CR-0007``."""
    return f"{CHANGE_REQUEST_PREFIX}{number:04d}"


def standard_change_code(number: int) -> str:
    """Format a catalogue number, e.g. 4 → ``SC-004``."""
    return f"{STANDARD_CHANGE_PREFIX}{number:03d}"


def save_with_next_number(
    highest_number: Callable[[], int], save: Callable[[int], SavedT]
) -> SavedT:
    for _ in range(NUMBERING_ATTEMPTS - 1):
        number = highest_number() + 1
        try:
            return save(number)
        except DuplicateError:
            logger.info("Number %s was taken by another request; retrying", number)
    return save(highest_number() + 1)

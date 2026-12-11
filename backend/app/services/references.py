"""System-generated identifiers shown to users (CR-0001, SC-001)."""

from __future__ import annotations

import logging
from typing import Callable, TypeVar

from app.exceptions import DuplicateError

logger = logging.getLogger(__name__)

CHANGE_REQUEST_PREFIX = "CR-"
STANDARD_CHANGE_PREFIX = "SC-"

#: How many times to try the next number before giving up with a 409.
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
    """Call ``save`` with the number after ``highest_number()``.

    Two requests saved at the same moment can both read the same highest
    number; the database's unique constraint lets only one of them have it.
    The other gets ``DuplicateError`` (already rolled back), so it reads the
    highest number again and tries the next one.
    """
    for _ in range(NUMBERING_ATTEMPTS - 1):
        number = highest_number() + 1
        try:
            return save(number)
        except DuplicateError:
            logger.info("Number %s was taken by another request; retrying", number)
    return save(highest_number() + 1)  # a third clash goes to the user as 409

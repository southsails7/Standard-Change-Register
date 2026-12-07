"""System-generated identifiers shown to users (CR-0001, SC-001)."""

from __future__ import annotations

CHANGE_REQUEST_PREFIX = "CR-"
STANDARD_CHANGE_PREFIX = "SC-"


def change_request_reference(number: int) -> str:
    """Format a change request number, e.g. 7 → ``CR-0007``."""
    return f"{CHANGE_REQUEST_PREFIX}{number:04d}"


def standard_change_code(number: int) -> str:
    """Format a catalogue number, e.g. 4 → ``SC-004``."""
    return f"{STANDARD_CHANGE_PREFIX}{number:03d}"

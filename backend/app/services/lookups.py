"""Fetching a row a request names, or answering 404."""

from __future__ import annotations

from typing import TypeVar

from app.exceptions import NotFoundError
from app.models import ChangeRequest
from app.repositories.change_request_repository import ChangeRequestRepository

FoundT = TypeVar("FoundT")


def require_found(entity: FoundT | None, name: str) -> FoundT:
    """Return ``entity``, or raise ``NotFoundError`` ("Product not found.")."""
    if entity is None:
        raise NotFoundError(f"{name} not found.")
    return entity


def find_change_request(
    repository: ChangeRequestRepository, change_id: int
) -> ChangeRequest:
    return require_found(repository.get(change_id), "Change request")

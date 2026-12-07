"""Data access for the health check."""

from __future__ import annotations

import logging
from typing import Callable, Protocol

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class HealthRepository(Protocol):
    """Interface the health service depends on (dependency inversion)."""

    def is_database_reachable(self) -> bool:
        """Return True if a trivial query against the database succeeds."""
        ...


class SqlAlchemyHealthRepository:
    """``HealthRepository`` implementation that runs ``SELECT 1``."""

    def __init__(self, session_provider: Callable[[], Session]) -> None:
        self._session_provider = session_provider

    def is_database_reachable(self) -> bool:
        """Run ``SELECT 1``; log and return False if the database errors."""
        try:
            self._session_provider().execute(text("SELECT 1"))
            return True
        except SQLAlchemyError:
            logger.exception("Database health check failed")
            return False

"""Business logic for the health check."""

from __future__ import annotations

from dataclasses import dataclass

from app.repositories.health_repository import HealthRepository


@dataclass(frozen=True)
class HealthStatus:
    """Result of a health check."""

    healthy: bool
    database: str
    version: str

    @property
    def status(self) -> str:
        """``"ok"`` when healthy, otherwise ``"degraded"``."""
        return "ok" if self.healthy else "degraded"


class HealthService:
    """Reports whether the application and its database are working."""

    def __init__(self, repository: HealthRepository, version: str) -> None:
        self._repository = repository
        self._version = version

    def check(self) -> HealthStatus:
        """Check the database and return the overall health status."""
        reachable = self._repository.is_database_reachable()
        return HealthStatus(
            healthy=reachable,
            database="ok" if reachable else "unreachable",
            version=self._version,
        )

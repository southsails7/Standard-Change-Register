"""Unit tests for ``HealthService`` using an in-memory fake repository."""

from app.services.health_service import HealthService


class FakeHealthRepository:
    """Fake that returns a fixed answer instead of querying a database."""

    def __init__(self, reachable: bool) -> None:
        self.reachable = reachable

    def is_database_reachable(self) -> bool:
        """Return the configured answer."""
        return self.reachable


def test_healthy_when_database_reachable() -> None:
    result = HealthService(FakeHealthRepository(True), version="abc123").check()

    assert result.healthy is True
    assert result.status == "ok"
    assert result.database == "ok"
    assert result.version == "abc123"


def test_degraded_when_database_unreachable() -> None:
    result = HealthService(FakeHealthRepository(False), version="abc123").check()

    assert result.healthy is False
    assert result.status == "degraded"
    assert result.database == "unreachable"

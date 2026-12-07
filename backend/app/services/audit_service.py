"""The single place where audit rows are written."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from app.clock import Clock
from app.models import AuditLog
from app.models.enums import AuditAction
from app.repositories.audit_repository import AuditRepository

logger = logging.getLogger(__name__)


class AuditService:
    """Records actions in the insert-only audit log.

    Every other service uses this class; routes never write audit rows. It
    does not commit: the calling service commits the audit row in the same
    transaction as the change it describes, so the two cannot get out of step.
    Never pass passwords or session tokens in ``details``.
    """

    def __init__(self, repository: AuditRepository, clock: Clock) -> None:
        self._repository = repository
        self._clock = clock

    def record(
        self,
        action: AuditAction,
        user_id: int,
        *,
        change_request_id: int | None = None,
        details: dict[str, Any] | None = None,
        at: datetime | None = None,
    ) -> AuditLog:
        """Stage an audit row and log it at INFO level.

        Args:
            action: What happened.
            user_id: Who did it.
            change_request_id: The change request involved, if any.
            details: Extra context, stored as JSON.
            at: When it happened; defaults to now (the seed passes past times).
        """
        entry = AuditLog(
            action=action.value,
            user_id=user_id,
            change_request_id=change_request_id,
            details=json.dumps(details, sort_keys=True) if details else None,
            created_at=at or self._clock.now(),
        )
        self._repository.add(entry)
        logger.info(
            "AUDIT %s user_id=%s change_request_id=%s",
            action.value,
            user_id,
            change_request_id,
        )
        return entry

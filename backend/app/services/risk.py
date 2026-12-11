"""Risk classification (US3) as a strategy: a new rule is a new
``RiskClassifier``, with no change to ``ChangeRequestService``."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.models import ChangeRequest
from app.models.enums import ChangeStatus, RiskLevel
from app.repositories.standard_change_repository import StandardChangeRepository


@dataclass(frozen=True)
class RiskAssessment:
    """The outcome of classifying a change request."""

    risk_level: RiskLevel
    reason: str
    standard_change_code: str | None = None

    @property
    def status(self) -> ChangeStatus:
        """Where a submitted request goes next: low risk is auto-approved."""
        if self.risk_level is RiskLevel.LOW:
            return ChangeStatus.AUTO_APPROVED
        return ChangeStatus.PENDING_REVIEW


class RiskClassifier(Protocol):
    def classify(self, change: ChangeRequest) -> RiskAssessment:
        """Decide the risk level of ``change``."""
        ...


class StandardChangeMatchClassifier:
    """Low risk only for an active standard change; "Something else" or a
    deactivated entry (rule 9) needs a reviewer."""

    MATCHED = "matched_standard_change"
    NO_MATCH = "no_standard_change"
    INACTIVE = "standard_change_inactive"

    def __init__(self, standard_changes: StandardChangeRepository) -> None:
        self._standard_changes = standard_changes

    def classify(self, change: ChangeRequest) -> RiskAssessment:
        """Look up the request's standard change and check it is active."""
        if change.standard_change_id is None:
            return RiskAssessment(RiskLevel.HIGH, self.NO_MATCH)
        entry = self._standard_changes.get(change.standard_change_id)
        if entry is None or not entry.is_active:
            code = entry.code if entry else None
            return RiskAssessment(RiskLevel.HIGH, self.INACTIVE, code)
        return RiskAssessment(RiskLevel.LOW, self.MATCHED, entry.code)

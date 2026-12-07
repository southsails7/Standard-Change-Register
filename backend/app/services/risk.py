"""Risk classification (US3), implemented as a strategy.

``ChangeRequestService`` depends only on the ``RiskClassifier`` protocol and
receives a concrete classifier from the composition root. A new rule (for
example "anything on the Platform product is high risk") can be added as
another class without editing the service (open/closed principle).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.models import ChangeRequest
from app.models.enums import ChangeStatus, RiskLevel
from app.repositories.standard_change_repository import StandardChangeRepository


@dataclass(frozen=True)
class RiskAssessment:
    """The outcome of classifying a change request.

    Attributes:
        risk_level: Low or high.
        reason: Short machine-readable reason, stored in the audit details.
        standard_change_code: The matched catalogue code (e.g. SC-004), if any.
    """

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
    """Interface for anything that can classify a change request."""

    def classify(self, change: ChangeRequest) -> RiskAssessment:
        """Decide the risk level of ``change``."""
        ...


class StandardChangeMatchClassifier:
    """Low risk only if the request matches an **active** standard change.

    "Something else" (no standard change) or a catalogue entry that has since
    been deactivated (business rule 9) is high risk and needs a reviewer.
    """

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

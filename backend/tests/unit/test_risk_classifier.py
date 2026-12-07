"""Unit tests for the risk classification strategy (US3, rule 9)."""

from __future__ import annotations

from app.models.enums import ChangeStatus, RiskLevel
from app.services.risk import RiskAssessment, StandardChangeMatchClassifier
from tests.fakes import (
    FakeStandardChangeRepository,
    make_change_request,
    make_standard_change,
)


def classifier_with(*entries) -> StandardChangeMatchClassifier:
    return StandardChangeMatchClassifier(FakeStandardChangeRepository(*entries))


def test_active_catalogue_match_is_low_risk_and_auto_approved() -> None:
    entry = make_standard_change(id=4, code="SC-004")

    result = classifier_with(entry).classify(make_change_request(standard_change_id=4))

    assert result == RiskAssessment(RiskLevel.LOW, "matched_standard_change", "SC-004")
    assert result.status is ChangeStatus.AUTO_APPROVED


def test_something_else_is_high_risk_and_needs_review() -> None:
    result = classifier_with().classify(make_change_request(standard_change_id=None))

    assert result.risk_level is RiskLevel.HIGH
    assert result.reason == "no_standard_change"
    assert result.standard_change_code is None
    assert result.status is ChangeStatus.PENDING_REVIEW


def test_deactivated_catalogue_entry_can_no_longer_be_matched() -> None:
    entry = make_standard_change(id=7, code="SC-007", is_active=False)

    result = classifier_with(entry).classify(make_change_request(standard_change_id=7))

    assert result == RiskAssessment(
        RiskLevel.HIGH, "standard_change_inactive", "SC-007"
    )
    assert result.status is ChangeStatus.PENDING_REVIEW


def test_missing_catalogue_entry_is_treated_as_high_risk() -> None:
    result = classifier_with().classify(make_change_request(standard_change_id=99))

    assert result.risk_level is RiskLevel.HIGH
    assert result.standard_change_code is None

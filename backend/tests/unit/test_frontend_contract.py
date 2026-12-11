"""The front end keeps its own copies of the back end's enums (as TypeScript
types and the audit filter's list). These tests fail when the two drift, for
example when a new audit action is added only here."""

from __future__ import annotations

import re
from enum import StrEnum
from pathlib import Path

import pytest

from app.models.enums import AuditAction, ChangeStatus, ReviewDecision, RiskLevel, Role
from app.services.access import Action

FRONTEND_API = Path(__file__).resolve().parents[3] / "frontend" / "src" / "api"


def _source(file: str) -> str:
    return (FRONTEND_API / file).read_text(encoding="utf-8")


def _string_literals(code: str) -> list[str]:
    return re.findall(r'"([^"]+)"', code)


def union_type(file: str, name: str) -> list[str]:
    """The members of ``export type Name = "a" | "b";``."""
    match = re.search(rf"export type {name} =([^;]+);", _source(file))
    assert match, f"type {name} not found in {file}"
    return _string_literals(match.group(1))


def const_array(file: str, name: str) -> list[str]:
    """The members of ``export const NAME = ["a", "b"] as const;``."""
    match = re.search(rf"export const {name} = \[([^\]]+)\]", _source(file))
    assert match, f"const {name} not found in {file}"
    return _string_literals(match.group(1))


def values(enum: type[StrEnum]) -> list[str]:
    return [member.value for member in enum]


@pytest.mark.parametrize(
    ("file", "type_name", "enum"),
    [
        ("auth.ts", "Role", Role),
        ("changeRequests.ts", "ChangeStatus", ChangeStatus),
        ("changeRequests.ts", "RiskLevel", RiskLevel),
        ("changeRequests.ts", "ChangeAction", Action),
        ("reviews.ts", "Decision", ReviewDecision),
    ],
)
def test_typescript_types_match_the_enums(
    file: str, type_name: str, enum: type[StrEnum]
) -> None:
    assert sorted(union_type(file, type_name)) == sorted(values(enum))


def test_audit_filter_offers_every_action_in_order() -> None:
    assert const_array("audit.ts", "AUDIT_ACTIONS") == values(AuditAction)

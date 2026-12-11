from __future__ import annotations

import re
from enum import StrEnum
from pathlib import Path

import pytest

from app.models.enums import AuditAction, ChangeStatus, ReviewDecision, RiskLevel, Role
from app.schemas import catalogue, change_requests, common, reviews
from app.services.access import Action

FRONTEND_API = Path(__file__).resolve().parents[3] / "frontend" / "src" / "api"


def _source(file: str) -> str:
    return (FRONTEND_API / file).read_text(encoding="utf-8")


def _string_literals(code: str) -> list[str]:
    return re.findall(r'"([^"]+)"', code)


def union_type(file: str, name: str) -> list[str]:
    match = re.search(rf"export type {name} =([^;]+);", _source(file))
    assert match, f"type {name} not found in {file}"
    return _string_literals(match.group(1))


def const_array(file: str, name: str) -> list[str]:
    match = re.search(rf"export const {name} = \[([^\]]+)\]", _source(file))
    assert match, f"const {name} not found in {file}"
    return _string_literals(match.group(1))


def number_constants(file: str) -> dict[str, int]:
    return {
        name: int(value)
        for name, value in re.findall(r"export const (\w+) = (\d+);", _source(file))
    }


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


def test_length_limits_match_the_schemas() -> None:
    assert number_constants("limits.ts") == {
        "CHANGE_TITLE_MIN": change_requests.TITLE_MIN,
        "CHANGE_TITLE_MAX": change_requests.TITLE_MAX,
        "CHANGE_DESCRIPTION_MIN": change_requests.DESCRIPTION_MIN,
        "CHANGE_DESCRIPTION_MAX": change_requests.DESCRIPTION_MAX,
        "COMMENT_MIN": reviews.COMMENT_MIN,
        "COMMENT_MAX": reviews.COMMENT_MAX,
        "PRODUCT_NAME_MIN": catalogue.PRODUCT_NAME_MIN,
        "PRODUCT_NAME_MAX": catalogue.PRODUCT_NAME_MAX,
        "PRODUCT_DESCRIPTION_MAX": catalogue.PRODUCT_DESCRIPTION_MAX,
        "SC_TITLE_MIN": catalogue.SC_TITLE_MIN,
        "SC_TITLE_MAX": catalogue.SC_TITLE_MAX,
        "SC_DESCRIPTION_MIN": catalogue.SC_DESCRIPTION_MIN,
        "SC_DESCRIPTION_MAX": catalogue.SC_DESCRIPTION_MAX,
        "SEARCH_MAX": common.SEARCH_MAX,
    }

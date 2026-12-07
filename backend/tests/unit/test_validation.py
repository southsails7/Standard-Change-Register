"""Unit tests for request validation helpers and the login schema."""

from __future__ import annotations

from datetime import date

import pytest
from flask import Flask
from pydantic import Field, ValidationError, field_validator

from app.api.validation import field_messages, parse_body, parse_query
from app.exceptions import BadRequestError, ValidationFailedError
from app.schemas.auth import EMAIL_FORMAT_MESSAGE, LoginRequest
from app.schemas.base import RequestSchema


class ExampleSchema(RequestSchema):
    """A schema exercising each kind of message."""

    title: str = Field(title="Title", min_length=5, max_length=10)
    name: str = Field(title="Name", min_length=1)
    planned_date: date | None = Field(default=None, title="Planned date")
    count: int | None = None

    @field_validator("name")
    @classmethod
    def no_digits(cls, value: str) -> str:
        if any(ch.isdigit() for ch in value):
            raise ValueError("Name must not contain numbers")
        return value


def messages(data: dict) -> dict[str, str]:
    with pytest.raises(ValidationError) as error:
        ExampleSchema.model_validate(data)
    return field_messages(error.value, ExampleSchema)


def test_missing_fields() -> None:
    assert messages({}) == {"title": "Enter title", "name": "Enter name"}


def test_length_messages() -> None:
    assert messages({"title": "abc", "name": "x"})["title"] == (
        "Title must be at least 5 characters"
    )
    assert messages({"title": "a" * 11, "name": "x"})["title"] == (
        "Title must be 10 characters or fewer"
    )


def test_empty_required_string_says_enter() -> None:
    assert messages({"title": "valid", "name": ""})["name"] == "Enter name"


def test_whitespace_is_trimmed_before_length_checks() -> None:
    assert messages({"title": "  ab  ", "name": "x"})["title"] == (
        "Title must be at least 5 characters"
    )


def test_custom_validator_message_is_used_as_is() -> None:
    assert messages({"title": "valid", "name": "R2D2"})["name"] == (
        "Name must not contain numbers"
    )


def test_bad_date_and_number_and_extra_field() -> None:
    result = messages(
        {"title": "valid", "name": "x", "planned_date": "31/02", "count": "x", "z": 1}
    )

    assert result["planned_date"] == "Planned date must be a real date"
    assert result["count"] == "Enter a valid count"
    assert result["z"] == "Z is not a recognised field"


def test_parse_body_rejects_non_json(app: Flask) -> None:
    with app.test_request_context("/", method="POST", data="not json"):
        with pytest.raises(BadRequestError):
            parse_body(ExampleSchema)


def test_parse_body_raises_validation_error_with_fields(app: Flask) -> None:
    with app.test_request_context("/", method="POST", json={"title": "abc"}):
        with pytest.raises(ValidationFailedError) as error:
            parse_body(ExampleSchema)

    assert set(error.value.fields) == {"title", "name"}


def test_parse_query_ignores_empty_values(app: Flask) -> None:
    with app.test_request_context("/?title=valid&name=x&planned_date="):
        result = parse_query(ExampleSchema)

    assert result.planned_date is None


def test_login_request_normalises_email_but_not_password() -> None:
    body = LoginRequest.model_validate(
        {
            "email": "  Alice.W@StandardChangeRegister.COM ",
            "password": " pw with spaces ",
        }
    )

    assert body.email == "alice.w@standardchangeregister.com"
    assert body.password == " pw with spaces "


@pytest.mark.parametrize(
    "email", ["nope", "a@b", "two@@standardchangeregister.com", "a b@x.uk"]
)
def test_login_request_rejects_badly_formatted_email(email: str) -> None:
    with pytest.raises(ValidationError) as error:
        LoginRequest.model_validate({"email": email, "password": "x"})

    assert field_messages(error.value, LoginRequest)["email"] == EMAIL_FORMAT_MESSAGE

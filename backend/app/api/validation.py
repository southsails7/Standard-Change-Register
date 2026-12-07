"""Shared helpers that run Pydantic schemas against the request.

Every route uses ``parse_body`` or ``parse_query`` instead of reading
``request`` directly, so validation and its error messages are identical
everywhere (no duplication).
"""

from __future__ import annotations

from typing import Any, TypeVar

from flask import request
from pydantic import BaseModel, ValidationError

from app.exceptions import BadRequestError, ValidationFailedError

SchemaT = TypeVar("SchemaT", bound=BaseModel)

VALIDATION_MESSAGE = "There is a problem with the information you entered."


def parse_body(schema: type[SchemaT]) -> SchemaT:
    """Validate the JSON request body against ``schema``.

    Raises:
        BadRequestError: the body is missing or is not a JSON object.
        ValidationFailedError: a field is invalid (one message per field).
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise BadRequestError("Send the request body as a JSON object.")
    return _validate(schema, data)


def parse_query(schema: type[SchemaT]) -> SchemaT:
    """Validate the query string against ``schema``.

    Empty values (``?status=``) are treated as not supplied, which is what a
    cleared filter in the UI sends.
    """
    data = {key: value for key, value in request.args.items() if value != ""}
    return _validate(schema, data)


def _validate(schema: type[SchemaT], data: dict[str, Any]) -> SchemaT:
    """Run the schema and convert Pydantic errors to ``ValidationFailedError``."""
    try:
        return schema.model_validate(data)
    except ValidationError as error:
        raise ValidationFailedError(
            VALIDATION_MESSAGE, fields=field_messages(error, schema)
        ) from error


def field_messages(error: ValidationError, schema: type[BaseModel]) -> dict[str, str]:
    """Turn Pydantic errors into one plain-English message per field.

    Field labels come from each field's ``title`` (for example "Title"), so
    messages read like "Title must be at least 5 characters".
    """
    messages: dict[str, str] = {}
    for item in error.errors():
        field = str(item["loc"][0]) if item["loc"] else "_schema"
        if field not in messages:
            messages[field] = _friendly_message(item, _label(schema, field))
    return messages


def _label(schema: type[BaseModel], field: str) -> str:
    """Human label for a field: its ``title``, or the name made readable."""
    info = schema.model_fields.get(field)
    if info is not None and info.title:
        return info.title
    return field.replace("_", " ").capitalize()


def _friendly_message(item: Any, label: str) -> str:
    """Map a Pydantic error type to a GOV.UK-style message."""
    error_type = item["type"]
    context = item.get("ctx") or {}
    if error_type == "missing":
        return f"Enter {label.lower()}"
    if error_type == "string_too_short":
        if context.get("min_length") == 1:
            return f"Enter {label.lower()}"
        return f"{label} must be at least {context.get('min_length')} characters"
    if error_type == "string_too_long":
        return f"{label} must be {context.get('max_length')} characters or fewer"
    if error_type == "value_error":
        # Raised by our own validators, whose message is already user-facing.
        return str(context.get("error", item["msg"]))
    if error_type in ("string_type", "int_parsing", "int_type"):
        return f"Enter a valid {label.lower()}"
    if error_type.startswith("date"):
        return f"{label} must be a real date"
    if error_type == "extra_forbidden":
        return f"{label} is not a recognised field"
    return f"{label} is not valid"

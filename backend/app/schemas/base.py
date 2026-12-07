"""Base classes shared by every schema."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class RequestSchema(BaseModel):
    """Base for request bodies and query strings.

    Unknown fields are rejected (so typos are caught) and surrounding
    whitespace is trimmed from every string.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ResponseSchema(BaseModel):
    """Base for response bodies; can be built from ORM objects or dataclasses."""

    model_config = ConfigDict(from_attributes=True)

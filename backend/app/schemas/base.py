"""Base classes shared by every schema."""

from __future__ import annotations

from typing import ClassVar

from pydantic import BaseModel, ConfigDict, model_validator


class RequestSchema(BaseModel):
    """Base for request bodies and query strings.

    Unknown fields are rejected (so typos are caught) and surrounding
    whitespace is trimmed from every string.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ResponseSchema(BaseModel):
    """Base for response bodies; can be built from ORM objects or dataclasses."""

    model_config = ConfigDict(from_attributes=True)


class UpdateSchema(RequestSchema):
    """Base for ``PATCH`` bodies: send only the fields that change.

    An empty body is refused, and so is ``null`` for any field listed in
    ``NOT_NULL`` (fields that are required when creating).
    """

    NOT_NULL: ClassVar[tuple[str, ...]] = ()

    @model_validator(mode="after")
    def check_something_to_change(self) -> "UpdateSchema":
        """Reject an empty body, and nulls for fields that are required."""
        if not self.model_fields_set:
            raise ValueError("Change at least one field.")
        for name in self.NOT_NULL:
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name.replace('_', ' ').capitalize()} is required.")
        return self

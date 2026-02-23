"""Unit tests for validator."""

import pytest
from pydantic import BaseModel

from genruntime.errors import ValidationError
from genruntime.validator import validate


class SimpleSchema(BaseModel):
    name: str
    value: int


def test_validate_parses_and_returns_model() -> None:
    parsed = validate('{"name": "x", "value": 42}', SimpleSchema)
    assert isinstance(parsed, SimpleSchema)
    assert parsed.name == "x"
    assert parsed.value == 42


def test_validate_raises_on_invalid_json() -> None:
    with pytest.raises(ValidationError) as exc_info:
        validate("not json", SimpleSchema)
    assert "not valid JSON" in str(exc_info.value)


def test_validate_raises_on_schema_mismatch() -> None:
    with pytest.raises(ValidationError) as exc_info:
        validate('{"name": "x"}', SimpleSchema)  # missing required 'value'
    assert "validation" in str(exc_info.value).lower()

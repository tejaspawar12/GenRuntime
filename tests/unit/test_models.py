"""Unit tests for GenRuntimeMeta schema."""

import pytest

from genruntime.models import GenRuntimeMeta


def test_meta_minimal() -> None:
    meta = GenRuntimeMeta(model="claude-3-haiku", provider="anthropic")
    assert meta.model == "claude-3-haiku"
    assert meta.provider == "anthropic"
    assert meta.retries == 0
    assert meta.status == "success"
    assert meta.request_id is None
    assert meta.latency_ms is None


def test_meta_full() -> None:
    meta = GenRuntimeMeta(
        request_id="req-123",
        model="claude-3-haiku",
        latency_ms=150.5,
        input_tokens=10,
        output_tokens=20,
        provider="mock",
        retries=1,
        status="success",
    )
    assert meta.request_id == "req-123"
    assert meta.latency_ms == 150.5
    assert meta.input_tokens == 10
    assert meta.output_tokens == 20
    assert meta.retries == 1


def test_meta_extra_forbidden() -> None:
    from pydantic import ValidationError as PydanticValidationError

    with pytest.raises(PydanticValidationError):
        GenRuntimeMeta(model="x", provider="y", unknown_field="z")  # type: ignore

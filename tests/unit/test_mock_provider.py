"""Unit tests for the mock provider."""

import pytest

from genruntime.models import GenRuntimeMeta
from genruntime.providers import MockProvider


def test_mock_provider_returns_configured_text_and_meta() -> None:
    provider = MockProvider(response_text="Custom reply", latency_ms=10.5)
    text, meta = provider.generate("Hello", model="mock-model")
    assert text == "Custom reply"
    assert isinstance(meta, GenRuntimeMeta)
    assert meta.model == "mock-model"
    assert meta.provider == "mock"
    assert meta.latency_ms == 10.5
    assert meta.request_id is not None
    assert meta.status == "success"


def test_mock_provider_default_response() -> None:
    provider = MockProvider()
    text, meta = provider.generate("Anything", model="test")
    assert text == "Hello from mock"
    assert meta.input_tokens == 0
    assert meta.output_tokens == 0
    assert meta.retries == 0


def test_mock_provider_deterministic_request_id_when_passed() -> None:
    provider = MockProvider()
    _, meta1 = provider.generate("Hi", model="m", request_id="fixed-id")
    assert meta1.request_id == "fixed-id"

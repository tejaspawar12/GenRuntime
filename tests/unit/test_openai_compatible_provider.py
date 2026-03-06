"""Unit tests for the OpenAI-compatible provider."""

import json

import httpx
import pytest

from genruntime.errors import ProviderError, TransientProviderError
from genruntime.providers.openai_compatible import OpenAICompatibleProvider

OPENAI_STYLE_200 = {
    "id": "gen-123",
    "model": "local/llama",
    "choices": [
        {"message": {"role": "assistant", "content": "Hello from mock"}, "index": 0}
    ],
    "usage": {"prompt_tokens": 5, "completion_tokens": 3},
}


def test_openai_compatible_provider_requires_base_url() -> None:
    """OpenAICompatibleProvider raises when base_url is empty."""
    with pytest.raises(ProviderError, match="GENRUNTIME_BASE_URL") as exc_info:
        OpenAICompatibleProvider(base_url="")
    assert exc_info.value.retryable is False

    with pytest.raises(ProviderError, match="GENRUNTIME_BASE_URL"):
        OpenAICompatibleProvider(base_url="   ")


def test_openai_compatible_provider_success_with_mock_transport() -> None:
    """Provider returns text and meta when mock transport returns 200 + valid JSON."""
    def _mock_200(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=OPENAI_STYLE_200,
        )

    transport = httpx.MockTransport(_mock_200)
    provider = OpenAICompatibleProvider(
        base_url="http://localhost/v1",
        transport=transport,
    )
    text, meta = provider.generate("Hi", model="local/llama")
    assert text == "Hello from mock"
    assert meta.provider == "openai_compatible"
    assert meta.model == "local/llama"
    assert meta.request_id == "gen-123"
    assert meta.input_tokens == 5
    assert meta.output_tokens == 3
    assert meta.status == "success"


def test_openai_compatible_provider_401_raises_non_retryable() -> None:
    """401 response raises ProviderError with retryable=False."""
    def _mock_401(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, text="Unauthorized")

    transport = httpx.MockTransport(_mock_401)
    provider = OpenAICompatibleProvider(
        base_url="http://localhost/v1",
        transport=transport,
    )
    with pytest.raises(ProviderError, match="auth failed") as exc_info:
        provider.generate("Hi", model="x")
    assert exc_info.value.retryable is False


def test_openai_compatible_provider_429_raises_transient() -> None:
    """429 response raises TransientProviderError."""
    def _mock_429(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, text="Rate limit")

    transport = httpx.MockTransport(_mock_429)
    provider = OpenAICompatibleProvider(
        base_url="http://localhost/v1",
        transport=transport,
    )
    with pytest.raises(TransientProviderError, match="rate limit"):
        provider.generate("Hi", model="x")


def test_openai_compatible_provider_500_raises_transient() -> None:
    """5xx response raises TransientProviderError."""
    def _mock_500(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="Internal error")

    transport = httpx.MockTransport(_mock_500)
    provider = OpenAICompatibleProvider(
        base_url="http://localhost/v1",
        transport=transport,
    )
    with pytest.raises(TransientProviderError, match="server error"):
        provider.generate("Hi", model="x")


def test_openai_compatible_provider_invalid_json_raises() -> None:
    """Invalid JSON body raises ProviderError (non-retryable)."""
    def _mock_invalid(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not json")

    transport = httpx.MockTransport(_mock_invalid)
    provider = OpenAICompatibleProvider(
        base_url="http://localhost/v1",
        transport=transport,
    )
    with pytest.raises(ProviderError, match="invalid JSON") as exc_info:
        provider.generate("Hi", model="x")
    assert exc_info.value.retryable is False


def test_openai_compatible_normalizes_base_url() -> None:
    """Base URL without /v1 gets /v1 appended; request goes to /v1/chat/completions."""
    seen_url: list[str] = []

    def _capture(request: httpx.Request) -> httpx.Response:
        seen_url.append(str(request.url))
        return httpx.Response(200, json=OPENAI_STYLE_200)

    transport = httpx.MockTransport(_capture)
    provider = OpenAICompatibleProvider(
        base_url="http://localhost",
        transport=transport,
    )
    provider.generate("Hi", model="m")
    assert len(seen_url) == 1
    assert seen_url[0].endswith("/chat/completions")
    assert "/v1/chat/completions" in seen_url[0]


def test_openai_compatible_sends_correct_body() -> None:
    """Request body contains model, messages, max_tokens (checked via mock transport)."""
    def _check_body(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body.get("model") == "my-model"
        assert body.get("messages") == [{"role": "user", "content": "Hello"}]
        assert "max_tokens" in body
        return httpx.Response(200, json=OPENAI_STYLE_200)

    transport = httpx.MockTransport(_check_body)
    provider = OpenAICompatibleProvider(
        base_url="http://localhost/v1",
        transport=transport,
    )
    provider.generate("Hello", model="my-model")

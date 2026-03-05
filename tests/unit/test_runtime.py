"""Unit tests for runtime."""

import json

import pytest
from pydantic import BaseModel

from genruntime.errors import ProviderError
from genruntime.models import GenRuntimeMeta
from genruntime.providers import MockProvider
from genruntime.providers.base import BaseProvider
from genruntime.runtime import GenRuntime, generate, generate_raw, generate_structured


def test_generate_raw_with_mock_provider(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """generate_raw with injected mock returns text and meta and logs one line."""
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "mock")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    provider = MockProvider(response_text="Mocked reply")
    text, meta = generate_raw("Hello", provider=provider)
    assert text == "Mocked reply"
    assert isinstance(meta, GenRuntimeMeta)
    assert meta.provider == "mock"
    assert meta.model  # from config default
    out, _ = capsys.readouterr()
    assert out.strip()
    log_line = json.loads(out.strip())
    assert log_line["provider"] == "mock"
    assert log_line.get("prompt_length") == 5
    assert log_line.get("response_length") == len("Mocked reply")


def test_generate_returns_gen_runtime_response(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """generate() returns GenRuntimeResponse with text and meta."""
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "mock")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    provider = MockProvider(response_text="Hi")
    response = generate("Hey", provider=provider)
    assert response.text == "Hi"
    assert response.meta.provider == "mock"
    assert response.meta.request_id is not None


def test_retry_on_transient_failure(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """When provider raises retryable ProviderError then succeeds, we get success and retries=1."""
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "mock")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    class FailOnceProvider(BaseProvider):
        def __init__(self) -> None:
            self._calls = 0

        def generate(self, prompt: str, model: str, **kwargs) -> tuple[str, GenRuntimeMeta]:
            self._calls += 1
            if self._calls == 1:
                raise ProviderError("transient", retryable=True)
            return ("ok", GenRuntimeMeta(model=model, provider="mock"))

    provider = FailOnceProvider()
    text, meta = generate_raw("Hi", provider=provider, max_retries=2)
    assert text == "ok"
    assert meta.retries == 1
    assert meta.status == "success"


def test_no_retry_on_non_retryable_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """When provider raises non-retryable ProviderError, we do not retry and raise."""
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "mock")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    class AuthFailProvider(BaseProvider):
        def generate(self, prompt: str, model: str, **kwargs) -> tuple[str, GenRuntimeMeta]:
            raise ProviderError("auth failed", retryable=False)

    provider = AuthFailProvider()
    with pytest.raises(ProviderError) as exc_info:
        generate_raw("Hi", provider=provider, max_retries=2)
    assert "auth failed" in str(exc_info.value)
    assert exc_info.value.retryable is False


class _SimpleSchema(BaseModel):
    name: str
    value: int


def test_generate_structured_returns_parsed_and_meta(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """generate_structured with mock returning JSON returns GenRuntimeStructuredResponse."""
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "mock")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    provider = MockProvider(response_text='{"name": "foo", "value": 10}')
    result = generate_structured("Return JSON", _SimpleSchema, provider=provider)
    assert result.parsed.name == "foo"
    assert result.parsed.value == 10
    assert result.meta.provider == "mock"
    assert result.meta.request_id is not None


def test_configure_overrides_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """configure() sets defaults used by from_env."""
    from genruntime import configure

    monkeypatch.delenv("GENRUNTIME_MODEL", raising=False)
    monkeypatch.delenv("GENRUNTIME_PROVIDER", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    configure(model="custom-model", max_retries=5)
    try:
        from genruntime.config import Config

        c = Config.from_env()
        assert c.model == "custom-model"
        assert c.max_retries == 5
    finally:
        from genruntime.config import DEFAULT_MAX_RETRIES, DEFAULT_MODEL_MOCK

        configure(model=DEFAULT_MODEL_MOCK, max_retries=DEFAULT_MAX_RETRIES)


def test_gen_runtime_class_generate() -> None:
    """GenRuntime().generate() uses instance provider and returns GenRuntimeResponse."""
    provider = MockProvider(response_text="from class")
    rt = GenRuntime(provider=provider)
    r = rt.generate("Hi")
    assert r.text == "from class"
    assert r.meta.provider == "mock"


def test_gen_runtime_class_generate_structured() -> None:
    """GenRuntime().generate_structured() returns parsed model and meta."""
    provider = MockProvider(response_text='{"name": "a", "value": 1}')
    rt = GenRuntime(provider=provider)
    result = rt.generate_structured("JSON please", _SimpleSchema)
    assert result.parsed.name == "a"
    assert result.parsed.value == 1
    assert result.meta.provider == "mock"


def test_generate_structured_retries_once_on_validation_failure() -> None:
    """When first response is invalid JSON, generate_structured retries once and succeeds."""

    class FailOnceProvider(BaseProvider):
        def __init__(self) -> None:
            self._calls = 0

        def generate(self, prompt: str, model: str, **kwargs) -> tuple[str, GenRuntimeMeta]:
            self._calls += 1
            if self._calls == 1:
                return ("not json", GenRuntimeMeta(model=model, provider="mock"))
            return ('{"name": "b", "value": 2}', GenRuntimeMeta(model=model, provider="mock"))

    provider = FailOnceProvider()
    result = generate_structured("JSON", _SimpleSchema, provider=provider)
    assert result.parsed.name == "b"
    assert result.parsed.value == 2


def test_generate_structured_raises_validation_error_after_retry() -> None:
    """When both responses fail validation, generate_structured raises ValidationError."""

    class AlwaysInvalidProvider(BaseProvider):
        def generate(self, prompt: str, model: str, **kwargs) -> tuple[str, GenRuntimeMeta]:
            return ("never valid json", GenRuntimeMeta(model=model, provider="mock"))

    from genruntime.errors import ValidationError

    provider = AlwaysInvalidProvider()
    with pytest.raises(ValidationError):
        generate_structured("x", _SimpleSchema, provider=provider)

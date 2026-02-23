"""Unit tests for the OpenAI provider."""

import pytest

from genruntime.errors import ProviderError
from genruntime.providers import OpenAIProvider


def test_openai_provider_requires_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """OpenAIProvider raises ProviderError when API key is missing."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ProviderError) as exc_info:
        OpenAIProvider(api_key="")
    assert "OPENAI_API_KEY" in str(exc_info.value)

    with pytest.raises(ProviderError) as exc_info:
        OpenAIProvider(api_key="   ")
    assert "OPENAI_API_KEY" in str(exc_info.value)
    assert exc_info.value.retryable is False

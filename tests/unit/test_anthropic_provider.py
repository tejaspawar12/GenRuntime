"""Unit tests for the Anthropic provider."""

import pytest

from genruntime.errors import ProviderError
from genruntime.providers import AnthropicProvider


def test_anthropic_provider_requires_api_key() -> None:
    """AnthropicProvider raises ProviderError when API key is missing."""
    with pytest.raises(ProviderError) as exc_info:
        AnthropicProvider(api_key="")
    assert "ANTHROPIC_API_KEY" in str(exc_info.value)

    with pytest.raises(ProviderError) as exc_info:
        AnthropicProvider(api_key="   ")
    assert "ANTHROPIC_API_KEY" in str(exc_info.value)

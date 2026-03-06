"""Unit tests for config."""

import pytest

from genruntime.config import (
    DEFAULT_MAX_RETRIES,
    DEFAULT_MODEL_MOCK,
    DEFAULT_TIMEOUT_SEC,
    Config,
)
from genruntime.errors import ConfigError


def test_config_from_env_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """With no env set, defaults are used; provider defaults to mock when no API key."""
    for key in (
        "GENRUNTIME_MODEL",
        "GENRUNTIME_TIMEOUT",
        "GENRUNTIME_MAX_RETRIES",
        "GENRUNTIME_PROVIDER",
        "ANTHROPIC_API_KEY",
        "OPENAI_API_KEY",
        "GENRUNTIME_BASE_URL",
        "GENRUNTIME_API_KEY",
        "GENRUNTIME_HEADERS_JSON",
    ):
        monkeypatch.delenv(key, raising=False)
    c = Config.from_env()
    assert c.model == DEFAULT_MODEL_MOCK
    assert c.timeout_sec == DEFAULT_TIMEOUT_SEC
    assert c.max_retries == DEFAULT_MAX_RETRIES
    assert c.provider == "mock"
    assert c.anthropic_api_key is None


def test_config_from_env_anthropic_when_key_set(monkeypatch: pytest.MonkeyPatch) -> None:
    """When ANTHROPIC_API_KEY and GENRUNTIME_MODEL set, provider is anthropic."""
    monkeypatch.delenv("GENRUNTIME_PROVIDER", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("GENRUNTIME_MODEL", "claude-3-5-haiku-20241022")
    c = Config.from_env()
    assert c.provider == "anthropic"
    assert c.anthropic_api_key == "sk-test"
    assert c.model == "claude-3-5-haiku-20241022"


def test_config_from_env_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    """GENRUNTIME_* env vars override defaults."""
    monkeypatch.setenv("GENRUNTIME_MODEL", "claude-3-opus")
    monkeypatch.setenv("GENRUNTIME_TIMEOUT", "120")
    monkeypatch.setenv("GENRUNTIME_MAX_RETRIES", "3")
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "mock")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    c = Config.from_env()
    assert c.model == "claude-3-opus"
    assert c.timeout_sec == 120.0
    assert c.max_retries == 3
    assert c.provider == "mock"


def test_get_default_provider_mock(monkeypatch: pytest.MonkeyPatch) -> None:
    """get_default_provider returns MockProvider when provider is mock."""
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "mock")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    from genruntime.config import get_default_provider
    from genruntime.providers import MockProvider
    p = get_default_provider()
    assert isinstance(p, MockProvider)


def test_config_provider_openai_and_get_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    """OpenAI provider + keys + model -> get_default_provider returns OpenAIProvider."""
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("GENRUNTIME_MODEL", "gpt-4o-mini")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    from genruntime.config import Config, get_default_provider
    from genruntime.providers import OpenAIProvider
    c = Config.from_env()
    assert c.provider == "openai"
    assert c.openai_api_key == "sk-test"
    assert c.model == "gpt-4o-mini"
    p = get_default_provider()
    assert isinstance(p, OpenAIProvider)


def test_config_raises_when_anthropic_no_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """ConfigError when provider=anthropic and ANTHROPIC_API_KEY not set."""
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "anthropic")
    monkeypatch.setenv("GENRUNTIME_MODEL", "claude-3-5-haiku")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(ConfigError, match="ANTHROPIC_API_KEY"):
        Config.from_env()


def test_config_raises_when_openai_no_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """ConfigError when provider=openai and OPENAI_API_KEY not set."""
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "openai")
    monkeypatch.setenv("GENRUNTIME_MODEL", "gpt-4o-mini")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ConfigError, match="OPENAI_API_KEY"):
        Config.from_env()


def test_config_raises_when_anthropic_no_model(monkeypatch: pytest.MonkeyPatch) -> None:
    """ConfigError when provider=anthropic and GENRUNTIME_MODEL not set."""
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.delenv("GENRUNTIME_MODEL", raising=False)
    with pytest.raises(ConfigError, match="Missing GENRUNTIME_MODEL"):
        Config.from_env()


def test_config_raises_unsupported_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    """ConfigError when GENRUNTIME_PROVIDER is unsupported."""
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "xyz")
    with pytest.raises(ConfigError, match="Unsupported provider"):
        Config.from_env()


def test_config_raises_invalid_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    """ConfigError when GENRUNTIME_TIMEOUT is not positive."""
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "mock")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("GENRUNTIME_TIMEOUT", "0")
    with pytest.raises(ConfigError, match="must be positive"):
        Config.from_env()


def test_config_raises_invalid_max_retries(monkeypatch: pytest.MonkeyPatch) -> None:
    """ConfigError when GENRUNTIME_MAX_RETRIES is negative."""
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "mock")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("GENRUNTIME_MAX_RETRIES", "-1")
    with pytest.raises(ConfigError, match=">= 0"):
        Config.from_env()


def test_config_openai_compatible_requires_base_url(monkeypatch: pytest.MonkeyPatch) -> None:
    """ConfigError when provider=openai_compatible and GENRUNTIME_BASE_URL not set."""
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "openai_compatible")
    monkeypatch.setenv("GENRUNTIME_MODEL", "local-model")
    monkeypatch.delenv("GENRUNTIME_BASE_URL", raising=False)
    with pytest.raises(ConfigError, match="GENRUNTIME_BASE_URL"):
        Config.from_env()


def test_config_openai_compatible_requires_model(monkeypatch: pytest.MonkeyPatch) -> None:
    """ConfigError when provider=openai_compatible and GENRUNTIME_MODEL not set."""
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "openai_compatible")
    monkeypatch.setenv("GENRUNTIME_BASE_URL", "http://localhost:1234/v1")
    monkeypatch.delenv("GENRUNTIME_MODEL", raising=False)
    with pytest.raises(ConfigError, match="Missing GENRUNTIME_MODEL"):
        Config.from_env()


def test_config_openai_compatible_and_get_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    """openai_compatible with base_url + model -> get_default_provider returns OpenAICompatibleProvider."""
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "openai_compatible")
    monkeypatch.setenv("GENRUNTIME_BASE_URL", "http://localhost:1234")
    monkeypatch.setenv("GENRUNTIME_MODEL", "local/llama")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    from genruntime.config import get_default_provider
    from genruntime.providers import OpenAICompatibleProvider
    c = Config.from_env()
    assert c.provider == "openai_compatible"
    assert c.openai_compatible_base_url == "http://localhost:1234"
    assert c.model == "local/llama"
    p = get_default_provider()
    assert isinstance(p, OpenAICompatibleProvider)

"""
Configuration from environment. 12-factor style; no secrets in code.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from genruntime.providers.base import BaseProvider

# Defaults in code (no secrets)
DEFAULT_MODEL = "claude-3-haiku-20240307"
DEFAULT_TIMEOUT_SEC = 60.0
DEFAULT_MAX_RETRIES = 2

ProviderKind = Literal["anthropic", "mock", "openai"]

# Global overrides set by configure(). Keys: model, timeout_sec, max_retries.
_config_overrides: dict[str, str | float | int] = {}


def configure(
    *,
    model: str | None = None,
    timeout: float | None = None,
    max_retries: int | None = None,
) -> None:
    """Set default model, timeout, and/or max_retries for function-based usage."""
    if model is not None:
        _config_overrides["model"] = model
    if timeout is not None:
        _config_overrides["timeout_sec"] = timeout
    if max_retries is not None:
        _config_overrides["max_retries"] = max_retries


@dataclass(frozen=True)
class Config:
    """Runtime configuration loaded from environment and configure() overrides."""

    model: str
    timeout_sec: float
    max_retries: int
    provider: ProviderKind
    anthropic_api_key: str | None  # Only set when provider is anthropic; never logged
    openai_api_key: str | None  # Only set when provider is openai; never logged

    @classmethod
    def from_env(cls) -> "Config":
        """Load config from environment and configure() overrides. Overrides take precedence."""
        model = _config_overrides.get("model")
        if model is None:
            model = os.environ.get("GENRUNTIME_MODEL", "").strip() or DEFAULT_MODEL
        else:
            model = str(model)

        timeout_sec = _config_overrides.get("timeout_sec")
        if timeout_sec is None:
            raw_timeout = os.environ.get("GENRUNTIME_TIMEOUT", "").strip()
            timeout_sec = float(raw_timeout) if raw_timeout else DEFAULT_TIMEOUT_SEC
        else:
            timeout_sec = float(timeout_sec)

        max_retries = _config_overrides.get("max_retries")
        if max_retries is None:
            raw_retries = os.environ.get("GENRUNTIME_MAX_RETRIES", "").strip()
            max_retries = int(raw_retries) if raw_retries else DEFAULT_MAX_RETRIES
        else:
            max_retries = int(max_retries)

        raw_provider = (os.environ.get("GENRUNTIME_PROVIDER", "") or "").strip().lower()
        if raw_provider in ("anthropic", "mock", "openai"):
            provider = raw_provider
        else:
            # Default: Claude-first, then OpenAI, then mock
            if os.environ.get("ANTHROPIC_API_KEY", "").strip():
                provider = "anthropic"
            elif os.environ.get("OPENAI_API_KEY", "").strip():
                provider = "openai"
            else:
                provider = "mock"

        anthropic_api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip() or None
        openai_api_key = os.environ.get("OPENAI_API_KEY", "").strip() or None
        return cls(
            model=model,
            timeout_sec=timeout_sec,
            max_retries=max_retries,
            provider=provider,
            anthropic_api_key=anthropic_api_key,
            openai_api_key=openai_api_key,
        )


def get_default_provider() -> "BaseProvider":
    """Return the default provider instance from current env config. Lazy import to avoid cycles."""
    from genruntime.providers import AnthropicProvider, MockProvider, OpenAIProvider

    config = Config.from_env()
    if config.provider == "anthropic":
        return AnthropicProvider(api_key=config.anthropic_api_key)
    if config.provider == "openai":
        return OpenAIProvider(api_key=config.openai_api_key)
    return MockProvider()

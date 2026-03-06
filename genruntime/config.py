"""
Configuration from environment. 12-factor style; no secrets in code.
Validates on load: fail fast with ConfigError for invalid or missing config.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from genruntime.errors import ConfigError

if TYPE_CHECKING:
    from genruntime.providers.base import BaseProvider

# Defaults: only used for mock provider or when explicitly set
DEFAULT_MODEL_MOCK = "mock-model"
DEFAULT_TIMEOUT_SEC = 60.0
DEFAULT_MAX_RETRIES = 2

ProviderKind = Literal["anthropic", "mock", "openai", "openai_compatible"]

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
    # openai_compatible: only set when provider is openai_compatible
    openai_compatible_base_url: str | None
    openai_compatible_api_key: str | None
    openai_compatible_headers_json: str | None

    @classmethod
    def from_env(cls) -> "Config":
        """
        Load config from environment and configure() overrides. Overrides take precedence.
        Validates and raises ConfigError for invalid or missing config (fail fast).
        """
        raw_provider = (os.environ.get("GENRUNTIME_PROVIDER", "") or "").strip().lower()
        if raw_provider and raw_provider not in (
            "anthropic",
            "mock",
            "openai",
            "openai_compatible",
        ):
            raise ConfigError(f"Unsupported provider: {raw_provider!r}")

        anthropic_api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip() or None
        openai_api_key = os.environ.get("OPENAI_API_KEY", "").strip() or None
        base_url = os.environ.get("GENRUNTIME_BASE_URL", "").strip() or None
        openai_compatible_api_key = os.environ.get("GENRUNTIME_API_KEY", "").strip() or None
        openai_compatible_headers = (
            os.environ.get("GENRUNTIME_HEADERS_JSON", "").strip() or None
        )

        if raw_provider in ("anthropic", "mock", "openai", "openai_compatible"):
            provider = raw_provider
        else:
            if anthropic_api_key:
                provider = "anthropic"
            elif openai_api_key:
                provider = "openai"
            else:
                provider = "mock"

        if provider == "anthropic" and not anthropic_api_key:
            raise ConfigError("ANTHROPIC_API_KEY is not configured")
        if provider == "openai" and not openai_api_key:
            raise ConfigError("OPENAI_API_KEY is not configured")
        if provider == "openai_compatible":
            if not base_url:
                raise ConfigError(
                    "GENRUNTIME_BASE_URL is required for openai_compatible provider"
                )

        model_override = _config_overrides.get("model")
        model_env = os.environ.get("GENRUNTIME_MODEL", "").strip()
        if model_override is not None:
            model = str(model_override).strip()
        else:
            model = model_env or None

        if provider in ("anthropic", "openai", "openai_compatible"):
            if not model:
                raise ConfigError(f"Missing GENRUNTIME_MODEL for provider={provider}")
        else:
            model = model or DEFAULT_MODEL_MOCK

        timeout_sec = _config_overrides.get("timeout_sec")
        if timeout_sec is None:
            raw_timeout = os.environ.get("GENRUNTIME_TIMEOUT", "").strip()
            timeout_sec = float(raw_timeout) if raw_timeout else DEFAULT_TIMEOUT_SEC
        else:
            timeout_sec = float(timeout_sec)
        if timeout_sec <= 0:
            raise ConfigError("GENRUNTIME_TIMEOUT must be positive")

        max_retries = _config_overrides.get("max_retries")
        if max_retries is None:
            raw_retries = os.environ.get("GENRUNTIME_MAX_RETRIES", "").strip()
            max_retries = int(raw_retries) if raw_retries else DEFAULT_MAX_RETRIES
        else:
            max_retries = int(max_retries)
        if max_retries < 0:
            raise ConfigError("GENRUNTIME_MAX_RETRIES must be >= 0")

        return cls(
            model=model,
            timeout_sec=timeout_sec,
            max_retries=max_retries,
            provider=provider,
            anthropic_api_key=anthropic_api_key,
            openai_api_key=openai_api_key,
            openai_compatible_base_url=base_url if provider == "openai_compatible" else None,
            openai_compatible_api_key=(
                openai_compatible_api_key if provider == "openai_compatible" else None
            ),
            openai_compatible_headers_json=(
                openai_compatible_headers if provider == "openai_compatible" else None
            ),
        )


def get_default_provider() -> "BaseProvider":
    """Return the default provider instance from current env config. Lazy import to avoid cycles."""
    from genruntime.providers import (
        AnthropicProvider,
        MockProvider,
        OpenAICompatibleProvider,
        OpenAIProvider,
    )

    config = Config.from_env()
    if config.provider == "anthropic":
        return AnthropicProvider(api_key=config.anthropic_api_key)
    if config.provider == "openai":
        return OpenAIProvider(api_key=config.openai_api_key)
    if config.provider == "openai_compatible":
        return OpenAICompatibleProvider(
            base_url=config.openai_compatible_base_url or "",
            api_key=config.openai_compatible_api_key,
            headers_json=config.openai_compatible_headers_json,
        )
    return MockProvider()

"""
GenRuntime exception hierarchy.

Use these consistently for runtime failures; avoid raising raw Exception.

GenRuntimeError
 ├─ ConfigError          — invalid or missing configuration
 ├─ ProviderError        — provider/API failures
 ├─ TransientProviderError — retryable provider failures (network, 5xx, rate limit)
 ├─ ValidationError      — schema validation failures
 └─ TimeoutError         — request timeout
"""

from typing import Optional


class GenRuntimeError(Exception):
    """Base exception for all GenRuntime runtime failures."""

    def __init__(self, message: str, cause: Optional[Exception] = None) -> None:
        super().__init__(message)
        self.message = message
        self.cause = cause


class ConfigError(GenRuntimeError):
    """Raised when configuration is invalid or missing (e.g. missing model or API key)."""

    pass


class ValidationError(GenRuntimeError):
    """Raised when structured output fails schema validation after retries."""

    pass


class ProviderError(GenRuntimeError):
    """Raised for provider/API failures: network, 4xx/5xx, rate limit, auth."""

    def __init__(
        self,
        message: str,
        cause: Optional[Exception] = None,
        *,
        retryable: bool = True,
    ) -> None:
        super().__init__(message, cause)
        self.retryable = retryable


class TransientProviderError(ProviderError):
    """Raised for retryable provider failures (e.g. network, 5xx, rate limit)."""

    def __init__(
        self,
        message: str,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(message, cause, retryable=True)


class TimeoutError(ProviderError):
    """Raised when the provider request times out."""

    def __init__(
        self,
        message: str,
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(message, cause, retryable=True)

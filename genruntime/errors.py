"""
GenRuntime exception hierarchy.

Use these consistently for runtime failures; avoid raising raw Exception.
"""

from typing import Optional


class GenRuntimeError(Exception):
    """Base exception for all GenRuntime runtime failures."""

    def __init__(self, message: str, cause: Optional[Exception] = None) -> None:
        super().__init__(message)
        self.message = message
        self.cause = cause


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

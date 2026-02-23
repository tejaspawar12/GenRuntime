"""
Mock provider for GenRuntime.

Deterministic, no network calls. Use for tests and demos when no API key is available.
Implements the same interface as BaseProvider; returns configurable text and metadata.
"""

import uuid
from typing import Any, Optional

from genruntime.models import GenRuntimeMeta
from genruntime.providers.base import BaseProvider


class MockProvider(BaseProvider):
    """
    Mock provider: returns configurable text and metadata. No network calls.
    Deterministic for tests; configurable via constructor or per-call overrides.
    """

    def __init__(
        self,
        *,
        response_text: str = "Hello from mock",
        latency_ms: Optional[float] = 0.0,
        input_tokens: Optional[int] = 0,
        output_tokens: Optional[int] = 0,
        retries: int = 0,
        status: str = "success",
    ) -> None:
        """
        Args:
            response_text: Default text to return from generate().
            latency_ms: Default latency in metadata.
            input_tokens: Default input token count.
            output_tokens: Default output token count.
            retries: Default retry count in metadata.
            status: Default status (success | error).
        """
        self._response_text = response_text
        self._latency_ms = latency_ms
        self._input_tokens = input_tokens
        self._output_tokens = output_tokens
        self._retries = retries
        self._status = status

    def generate(
        self,
        prompt: str,
        model: str,
        **kwargs: Any,
    ) -> tuple[str, GenRuntimeMeta]:
        """
        Return configured text and metadata. No network call.
        request_id is generated per call. Optional kwargs can override defaults
        for tests (e.g. request_id=... for determinism).
        """
        request_id = kwargs.pop("request_id", None) or str(uuid.uuid4())
        meta = GenRuntimeMeta(
            request_id=request_id,
            model=model,
            latency_ms=self._latency_ms,
            input_tokens=self._input_tokens,
            output_tokens=self._output_tokens,
            provider="mock",
            retries=self._retries,
            status=self._status,
        )
        return (self._response_text, meta)

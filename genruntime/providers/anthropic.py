"""
Anthropic Claude provider for GenRuntime.

Uses the Anthropic Messages API. Requires ANTHROPIC_API_KEY in the environment.
"""

import os
import time
from typing import Any

from genruntime.errors import ProviderError
from genruntime.models import GenRuntimeMeta
from genruntime.providers.base import BaseProvider


def _get_text_from_content(content: list) -> str:
    """Extract and join text from message content blocks (e.g. text, thinking)."""
    parts = []
    for block in content:
        text = getattr(block, "text", None)
        if text is not None:
            parts.append(text)
    return "".join(parts) if parts else ""


class AnthropicProvider(BaseProvider):
    """
    Anthropic Claude provider using the Messages API.
    Reads API key from ANTHROPIC_API_KEY; fails fast if missing.
    """

    def __init__(self, *, api_key: str | None = None) -> None:
        """
        Args:
            api_key: Anthropic API key. If None, reads from ANTHROPIC_API_KEY env var.
        """
        self._api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not self._api_key or not self._api_key.strip():
            raise ProviderError(
                "ANTHROPIC_API_KEY is not set. Set the environment variable or pass api_key=...",
                retryable=False,
            )

    def generate(
        self,
        prompt: str,
        model: str,
        **kwargs: Any,
    ) -> tuple[str, GenRuntimeMeta]:
        """
        Call Anthropic Messages API and return (text, metadata).
        Supports timeout (seconds) and max_tokens via kwargs.
        """
        import anthropic
        from anthropic import (
            APIConnectionError,
            APITimeoutError,
            AuthenticationError,
            InternalServerError,
            RateLimitError,
        )

        timeout_sec = kwargs.get("timeout")
        max_tokens = kwargs.get("max_tokens", 1024)

        try:
            client = anthropic.Anthropic(api_key=self._api_key)
        except Exception as e:
            raise ProviderError(f"Failed to create Anthropic client: {e}", cause=e) from e

        start = time.perf_counter()
        try:
            create_kw: dict[str, Any] = {
                "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}],
                "model": model,
            }
            if timeout_sec is not None:
                create_kw["timeout"] = float(timeout_sec)

            response = client.messages.create(**create_kw)
        except (APITimeoutError, APIConnectionError) as e:
            elapsed_ms = (time.perf_counter() - start) * 1000
            raise ProviderError(
                f"Anthropic request failed: {e!s}",
                cause=e,
            ) from e
        except (RateLimitError, InternalServerError) as e:
            # Transient; caller may retry
            raise ProviderError(
                f"Anthropic API error (retryable): {e!s}",
                cause=e,
            ) from e
        except AuthenticationError as e:
            raise ProviderError(
                f"Anthropic authentication failed: {e!s}",
                cause=e,
                retryable=False,
            ) from e
        except anthropic.APIStatusError as e:
            raise ProviderError(
                f"Anthropic API error: {e!s}",
                cause=e,
            ) from e
        except Exception as e:
            raise ProviderError(
                f"Anthropic request failed: {e!s}",
                cause=e,
            ) from e

        elapsed_ms = (time.perf_counter() - start) * 1000
        text = _get_text_from_content(response.content)
        usage = response.usage
        model_str = (
            response.model
            if isinstance(response.model, str)
            else getattr(response.model, "id", str(response.model))
        )
        meta = GenRuntimeMeta(
            request_id=getattr(response, "id", None),
            model=model_str,
            latency_ms=round(elapsed_ms, 2),
            input_tokens=getattr(usage, "input_tokens", None),
            output_tokens=getattr(usage, "output_tokens", None),
            provider="anthropic",
            retries=0,
            status="success",
        )
        return (text, meta)

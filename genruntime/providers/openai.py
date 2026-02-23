"""
OpenAI provider for GenRuntime.

Uses the OpenAI Chat Completions API. Requires OPENAI_API_KEY in the environment.
"""

import os
import time
from typing import Any

from genruntime.errors import ProviderError
from genruntime.models import GenRuntimeMeta
from genruntime.providers.base import BaseProvider


class OpenAIProvider(BaseProvider):
    """
    OpenAI provider using the Chat Completions API.
    Reads API key from OPENAI_API_KEY; fails fast if missing.
    """

    def __init__(self, *, api_key: str | None = None) -> None:
        """
        Args:
            api_key: OpenAI API key. If None, reads from OPENAI_API_KEY env var.
        """
        self._api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not self._api_key or not self._api_key.strip():
            raise ProviderError(
                "OPENAI_API_KEY is not set. Set the environment variable or pass api_key=...",
                retryable=False,
            )

    def generate(
        self,
        prompt: str,
        model: str,
        **kwargs: Any,
    ) -> tuple[str, GenRuntimeMeta]:
        """
        Call OpenAI Chat Completions API and return (text, metadata).
        Supports timeout (seconds) and max_tokens via kwargs.
        """
        from openai import OpenAI
        from openai import (
            APIConnectionError,
            APITimeoutError,
            AuthenticationError,
            RateLimitError,
        )

        timeout_sec = kwargs.get("timeout")
        max_tokens = kwargs.get("max_tokens", 1024)

        try:
            client = OpenAI(api_key=self._api_key)
        except Exception as e:
            raise ProviderError(f"Failed to create OpenAI client: {e}", cause=e) from e

        start = time.perf_counter()
        try:
            create_kw: dict[str, Any] = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens,
            }
            if timeout_sec is not None:
                create_kw["timeout"] = float(timeout_sec)

            response = client.chat.completions.create(**create_kw)
        except (APITimeoutError, APIConnectionError) as e:
            raise ProviderError(
                f"OpenAI request failed: {e!s}",
                cause=e,
            ) from e
        except RateLimitError as e:
            raise ProviderError(
                f"OpenAI API error (retryable): {e!s}",
                cause=e,
            ) from e
        except AuthenticationError as e:
            raise ProviderError(
                f"OpenAI authentication failed: {e!s}",
                cause=e,
                retryable=False,
            ) from e
        except Exception as e:
            # APIError, InternalServerError, etc. — treat as retryable by default
            raise ProviderError(
                f"OpenAI API error: {e!s}",
                cause=e,
            ) from e

        elapsed_ms = (time.perf_counter() - start) * 1000
        choice = response.choices[0] if response.choices else None
        text = (choice.message.content or "") if choice and choice.message else ""
        usage = response.usage
        input_tokens = getattr(usage, "prompt_tokens", None) if usage else None
        output_tokens = getattr(usage, "completion_tokens", None) if usage else None
        meta = GenRuntimeMeta(
            request_id=getattr(response, "id", None),
            model=response.model or model,
            latency_ms=round(elapsed_ms, 2),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            provider="openai",
            retries=0,
            status="success",
        )
        return (text, meta)

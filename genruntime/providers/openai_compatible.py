"""
OpenAI-compatible HTTP provider for GenRuntime.

Calls any server that implements OpenAI-style POST /chat/completions (e.g. LM Studio,
vLLM, gateways). Uses httpx (sync). Same retries, logging, and metadata as other providers.
"""

import json
import time
from typing import Any

import httpx

from genruntime.errors import ProviderError, TransientProviderError
from genruntime.models import GenRuntimeMeta
from genruntime.providers.base import BaseProvider


def _normalize_base_url(base_url: str) -> str:
    """Ensure base_url ends with /v1 or /v1/ for chat/completions."""
    base = base_url.rstrip("/")
    if base.endswith("/v1"):
        return base
    if base.endswith("/v1/"):
        return base.rstrip("/")
    return f"{base}/v1" if base else "/v1"


class OpenAICompatibleProvider(BaseProvider):
    """
    HTTP provider for OpenAI-compatible inference servers (LM Studio, vLLM, etc.).
    Requires base_url and model; optional api_key and headers.
    """

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str | None = None,
        headers_json: str | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        if not base_url or not base_url.strip():
            raise ProviderError(
                "GENRUNTIME_BASE_URL is required for openai_compatible provider",
                retryable=False,
            )
        self._base_url = _normalize_base_url(base_url.strip())
        self._api_key = (api_key or "").strip() or None
        self._headers: dict[str, str] = {}
        if self._api_key:
            self._headers["Authorization"] = f"Bearer {self._api_key}"
        if headers_json:
            try:
                extra = json.loads(headers_json)
                if isinstance(extra, dict):
                    self._headers.update({str(k): str(v) for k, v in extra.items()})
            except json.JSONDecodeError:
                pass  # ignore invalid JSON
        self._transport = transport

    def generate(
        self,
        prompt: str,
        model: str,
        **kwargs: Any,
    ) -> tuple[str, GenRuntimeMeta]:
        """
        POST to {base_url}/chat/completions; return (text, meta).
        Supports timeout (seconds) and max_tokens via kwargs.
        """
        timeout_sec = kwargs.get("timeout")
        max_tokens = kwargs.get("max_tokens", 1024)
        url = f"{self._base_url}/chat/completions"
        payload: dict[str, Any] = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
        }
        req_headers = {"Content-Type": "application/json", **self._headers}
        start = time.perf_counter()
        timeout = float(timeout_sec) if timeout_sec else 60.0
        try:
            client_kw: dict[str, Any] = {"timeout": timeout}
            if self._transport is not None:
                client_kw["transport"] = self._transport
            with httpx.Client(**client_kw) as client:
                response = client.post(url, json=payload, headers=req_headers)
        except httpx.TimeoutException as e:
            raise TransientProviderError(
                f"OpenAI-compatible request timed out: {e!s}",
                cause=e,
            ) from e
        except httpx.ConnectError as e:
            raise TransientProviderError(
                f"OpenAI-compatible connection failed: {e!s}",
                cause=e,
            ) from e
        except httpx.RequestError as e:
            raise TransientProviderError(
                f"OpenAI-compatible request failed: {e!s}",
                cause=e,
            ) from e

        elapsed_ms = (time.perf_counter() - start) * 1000

        if response.status_code == 401 or response.status_code == 403:
            raise ProviderError(
                f"OpenAI-compatible auth failed: {response.status_code} {response.text[:200]!r}",
                retryable=False,
            ) from None
        if response.status_code == 404:
            raise ProviderError(
                f"OpenAI-compatible endpoint not found (404). Check GENRUNTIME_BASE_URL.",
                retryable=False,
            ) from None
        if response.status_code == 400:
            raise ProviderError(
                f"OpenAI-compatible bad request: {response.text[:200]!r}",
                retryable=False,
            ) from None
        if response.status_code == 429:
            raise TransientProviderError(
                f"OpenAI-compatible rate limit: {response.text[:200]!r}",
            ) from None
        if response.status_code >= 500:
            raise TransientProviderError(
                f"OpenAI-compatible server error: {response.status_code} {response.text[:200]!r}",
            ) from None
        if response.status_code != 200:
            raise ProviderError(
                f"OpenAI-compatible error: {response.status_code} {response.text[:200]!r}",
                retryable=False,
            ) from None

        try:
            data = response.json()
        except json.JSONDecodeError as e:
            raise ProviderError(
                f"OpenAI-compatible invalid JSON response: {e!s}",
                cause=e,
                retryable=False,
            ) from e

        choices = data.get("choices") if isinstance(data, dict) else None
        if not choices or not isinstance(choices, list):
            raise ProviderError(
                "OpenAI-compatible response missing choices",
                retryable=False,
            ) from None
        first = choices[0]
        if not isinstance(first, dict):
            raise ProviderError(
                "OpenAI-compatible invalid choices format",
                retryable=False,
            ) from None
        message = first.get("message")
        if not isinstance(message, dict):
            raise ProviderError(
                "OpenAI-compatible response missing message",
                retryable=False,
            ) from None
        text = message.get("content") or ""
        if not isinstance(text, str):
            text = str(text)
        usage = data.get("usage") if isinstance(data, dict) else None
        input_tokens = None
        output_tokens = None
        if isinstance(usage, dict):
            input_tokens = usage.get("prompt_tokens")
            output_tokens = usage.get("completion_tokens")
        request_id = data.get("id") if isinstance(data, dict) else None
        if request_id is not None:
            request_id = str(request_id)
        model_used = data.get("model") if isinstance(data, dict) else model
        if model_used is not None:
            model_used = str(model_used)
        else:
            model_used = model
        meta = GenRuntimeMeta(
            request_id=request_id,
            model=model_used,
            latency_ms=round(elapsed_ms, 2),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            provider="openai_compatible",
            retries=0,
            status="success",
        )
        return (text, meta)

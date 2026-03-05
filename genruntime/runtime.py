"""
Orchestration: receive request → call provider → (optional) validate → log → return.
Includes retry with backoff and generate() / generate_structured().
"""

import time
import uuid
from typing import Any, TypeVar

from pydantic import BaseModel

from genruntime.config import Config, get_default_provider
from genruntime.errors import ProviderError, ValidationError
from genruntime.logger import log_request
from genruntime.models import GenRuntimeMeta, GenRuntimeResponse, GenRuntimeStructuredResponse
from genruntime.providers.base import BaseProvider
from genruntime.validator import validate as validate_schema
from genruntime.version import __version__ as genruntime_version

T = TypeVar("T", bound=BaseModel)


def _resolve_provider(provider: BaseProvider | None) -> BaseProvider:
    if provider is not None:
        return provider
    return get_default_provider()


def _generate_one(
    prompt: str,
    provider: BaseProvider,
    resolved_model: str,
    timeout_sec: float | None,
) -> tuple[str, GenRuntimeMeta]:
    """Single attempt: call provider and return (text, meta). No retry, no log."""
    kwargs: dict[str, Any] = {}
    if timeout_sec is not None:
        kwargs["timeout"] = timeout_sec
    return provider.generate(prompt, model=resolved_model, **kwargs)


def generate_raw(
    prompt: str,
    *,
    model: str | None = None,
    timeout: float | None = None,
    max_retries: int | None = None,
    provider: BaseProvider | None = None,
) -> tuple[str, GenRuntimeMeta]:
    """
    Request path with retries: get provider → call with retry/backoff → log → return (text, meta).
    Used by generate() and the API layer.
    """
    config = Config.from_env()
    resolved_provider = _resolve_provider(provider)
    resolved_model = model or config.model
    timeout_sec = timeout if timeout is not None else config.timeout_sec
    max_retries = max_retries if max_retries is not None else config.max_retries
    request_id = str(uuid.uuid4())

    last_error: Exception | None = None
    attempt = 0
    retries_used = 0

    while True:
        try:
            text, meta = _generate_one(
                prompt, resolved_provider, resolved_model, timeout_sec
            )
            meta = meta.model_copy(
                update={
                    "request_id": request_id,
                    "retries": retries_used,
                    "genruntime_version": genruntime_version,
                }
            )
            log_request(
                meta,
                prompt_length=len(prompt),
                response_length=len(text),
                prompt=prompt,
            )
            return (text, meta)
        except ProviderError as e:
            last_error = e
            if not getattr(e, "retryable", True) or attempt >= max_retries:
                # Log failure and re-raise
                failure_meta = GenRuntimeMeta(
                    request_id=request_id,
                    model=resolved_model,
                    latency_ms=None,
                    input_tokens=None,
                    output_tokens=None,
                    provider=resolved_provider.__class__.__name__.replace("Provider", "").lower(),
                    retries=retries_used,
                    status="error",
                    genruntime_version=genruntime_version,
                )
                log_request(
                    failure_meta,
                    prompt_length=len(prompt),
                    response_length=0,
                    prompt=prompt,
                    extra={"error": str(e), "error_type": type(e).__name__},
                )
                raise
            attempt += 1
            retries_used += 1
            time.sleep(0.5 * (2 ** (attempt - 1)))
        except Exception as e:
            last_error = e
            failure_meta = GenRuntimeMeta(
                request_id=request_id,
                model=resolved_model,
                latency_ms=None,
                input_tokens=None,
                output_tokens=None,
                provider=resolved_provider.__class__.__name__.replace("Provider", "").lower(),
                retries=retries_used,
                status="error",
                genruntime_version=genruntime_version,
            )
            log_request(
                failure_meta,
                prompt_length=len(prompt),
                response_length=0,
                prompt=prompt,
                extra={"error": str(e), "error_type": type(e).__name__},
            )
            raise

    raise last_error  # unreachable


def generate(
    prompt: str,
    *,
    model: str | None = None,
    timeout: float | None = None,
    max_retries: int | None = None,
    provider: BaseProvider | None = None,
) -> GenRuntimeResponse:
    """
    Run inference with retries and logging. Returns GenRuntimeResponse(text=..., meta=...).
    Options override config: model, timeout, max_retries.
    """
    text, meta = generate_raw(
        prompt,
        model=model,
        timeout=timeout,
        max_retries=max_retries,
        provider=provider,
    )
    return GenRuntimeResponse(text=text, meta=meta)


def generate_structured(
    prompt: str,
    schema: type[T],
    *,
    model: str | None = None,
    timeout: float | None = None,
    max_retries: int | None = None,
    provider: BaseProvider | None = None,
) -> GenRuntimeStructuredResponse:
    """
    Run inference, parse response as JSON, validate with schema.
    Returns GenRuntimeStructuredResponse(parsed=..., meta=...).
    On validation failure, retries once (one more inference then validate).
    """
    text, meta = generate_raw(
        prompt,
        model=model,
        timeout=timeout,
        max_retries=max_retries,
        provider=provider,
    )
    try:
        parsed = validate_schema(text, schema)
        return GenRuntimeStructuredResponse(parsed=parsed, meta=meta)
    except ValidationError:
        # Retry once: one more generate then validate
        text, meta = generate_raw(
            prompt,
            model=model,
            timeout=timeout,
            max_retries=max_retries,
            provider=provider,
        )
        parsed = validate_schema(text, schema)
        return GenRuntimeStructuredResponse(parsed=parsed, meta=meta)


class GenRuntime:
    """
    Runtime instance with optional configured defaults.
    .generate() and .generate_structured() delegate to the same logic as the module-level functions.
    """

    def __init__(
        self,
        *,
        provider: BaseProvider | None = None,
        model: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> None:
        self._provider = provider
        self._model = model
        self._timeout = timeout
        self._max_retries = max_retries

    def generate(
        self,
        prompt: str,
        *,
        model: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> GenRuntimeResponse:
        """Run inference with instance defaults (and optional overrides)."""
        return generate(
            prompt,
            model=model or self._model,
            timeout=timeout if timeout is not None else self._timeout,
            max_retries=max_retries if max_retries is not None else self._max_retries,
            provider=self._provider,
        )

    def generate_structured(
        self,
        prompt: str,
        schema: type[T],
        *,
        model: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> GenRuntimeStructuredResponse:
        """Run structured inference with instance defaults (and optional overrides)."""
        return generate_structured(
            prompt,
            schema,
            model=model or self._model,
            timeout=timeout if timeout is not None else self._timeout,
            max_retries=max_retries if max_retries is not None else self._max_retries,
            provider=self._provider,
        )

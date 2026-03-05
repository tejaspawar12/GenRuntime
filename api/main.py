"""
FastAPI app: thin wrapper over genruntime. Single source of truth — same runtime as the library.
POST /generate and GET /health. Structured error responses (no raw stack traces).
"""

import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

from genruntime import generate
from genruntime.errors import ConfigError, GenRuntimeError, ProviderError, ValidationError
from genruntime.metrics import get_metrics, record_error, record_success
from genruntime.version import __version__ as genruntime_version


def _error_type(exc: GenRuntimeError) -> str:
    if isinstance(exc, ConfigError):
        return "config_error"
    if isinstance(exc, ValidationError):
        return "validation_error"
    if isinstance(exc, ProviderError):
        return "provider_error"
    return "genruntime_error"


def _genruntime_error_handler(request: Request, exc: GenRuntimeError) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None) or str(uuid.uuid4())
    body = {
        "error": {
            "type": _error_type(exc),
            "message": str(exc),
            "request_id": request_id,
        }
    }
    if isinstance(exc, ConfigError):
        status = 503
    elif isinstance(exc, ValidationError):
        status = 422
    elif isinstance(exc, ProviderError):
        status = 502
    else:
        status = 500
    return JSONResponse(content=body, status_code=status)


app = FastAPI(
    title="GenRuntime API",
    description="LLM-as-a-Service: reliable, observable inference. Same runtime as the library.",
    version=genruntime_version,
)
app.add_exception_handler(GenRuntimeError, _genruntime_error_handler)


class GenerateRequest(BaseModel):
    """POST /generate body."""

    prompt: str
    model: str | None = None


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness probe. Returns 200 with {"status": "ok"}."""
    return {"status": "ok"}


@app.get("/ready")
def ready() -> JSONResponse:
    """
    Readiness probe. Config.from_env() validates config; raises ConfigError if invalid.
    No provider ping (no API call). Returns 200 if ready, 503 if not.
    """
    try:
        from genruntime.config import Config

        Config.from_env()
        return JSONResponse(content={"status": "ready"}, status_code=200)
    except ConfigError as e:
        return JSONResponse(
            content={"status": "not_ready", "reason": str(e)},
            status_code=503,
        )
    except Exception as e:
        return JSONResponse(
            content={"status": "not_ready", "reason": str(e)},
            status_code=503,
        )


@app.post("/generate")
def generate_endpoint(body: GenerateRequest) -> dict:
    """
    Run inference. Body: {"prompt": "...", "model": "optional"}.
    Returns {"response": "...", "model": "...", "usage": {...}, "request_id": "..."}.
    Uses the same genruntime.generate() as the library (single source of truth).
    """
    prompt = body.prompt
    model = body.model

    try:
        response = generate(prompt, model=model)
    except GenRuntimeError:
        try:
            from genruntime.config import Config
            record_error(model or Config.from_env().model)
        except Exception:
            record_error(model or "unknown")
        raise
    except Exception as e:
        try:
            from genruntime.config import Config
            record_error(model or Config.from_env().model)
        except Exception:
            record_error(model or "unknown")
        raise HTTPException(status_code=502, detail=str(e)) from e

    meta = response.meta
    if meta.latency_ms is not None:
        record_success(meta.model, meta.latency_ms / 1000.0)
    else:
        record_success(meta.model, 0.0)
    usage: dict = {}
    if meta.input_tokens is not None:
        usage["input_tokens"] = meta.input_tokens
    if meta.output_tokens is not None:
        usage["output_tokens"] = meta.output_tokens

    return {
        "response": response.text,
        "model": meta.model,
        "usage": usage,
        "request_id": meta.request_id,
    }


@app.get("/metrics")
def metrics() -> Response:
    """Prometheus metrics (request count, latency histogram, error count)."""
    return Response(content=get_metrics(), media_type="text/plain; version=0.0.4; charset=utf-8")

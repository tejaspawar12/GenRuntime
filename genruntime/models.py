"""
Shared Pydantic models for GenRuntime.

GenRuntimeMeta is the single schema for metadata across logs, API responses,
and provider return values. Keeps everything consistent (platform-engineering signal).
"""

from typing import Generic, Optional, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class GenRuntimeMeta(BaseModel):
    """Metadata for every inference request/response. Used in logs and API responses."""

    request_id: Optional[str] = Field(default=None, description="Unique request identifier")
    model: str = Field(..., description="Model identifier used for this request")
    latency_ms: Optional[float] = Field(default=None, description="Total latency in milliseconds")
    input_tokens: Optional[int] = Field(default=None, description="Input token count from provider")
    output_tokens: Optional[int] = Field(
        default=None, description="Output token count from provider"
    )
    provider: str = Field(..., description="Provider name (e.g. anthropic, mock)")
    retries: int = Field(default=0, description="Number of retries performed")
    status: str = Field(default="success", description="success | error")
    genruntime_version: Optional[str] = Field(
        default=None, description="GenRuntime package version"
    )

    model_config = {"extra": "forbid"}


class GenRuntimeResponse:
    """Standard response from generate(): text and metadata."""

    __slots__ = ("text", "meta")

    def __init__(self, text: str, meta: GenRuntimeMeta) -> None:
        self.text = text
        self.meta = meta


class GenRuntimeStructuredResponse(Generic[T]):
    """Response from generate_structured(): parsed Pydantic model and metadata."""

    __slots__ = ("parsed", "meta")

    def __init__(self, parsed: T, meta: GenRuntimeMeta) -> None:
        self.parsed = parsed
        self.meta = meta

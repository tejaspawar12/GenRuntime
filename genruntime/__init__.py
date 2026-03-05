# GenRuntime: LLM-as-a-Service runtime
# Public API (v0.1): 8 items — generate, generate_structured, configure, GenRuntime,
# GenRuntimeResponse, GenRuntimeStructuredResponse, GenRuntimeError, ValidationError

from genruntime.config import configure
from genruntime.errors import ConfigError, GenRuntimeError, ValidationError
from genruntime.models import GenRuntimeResponse, GenRuntimeStructuredResponse
from genruntime.runtime import GenRuntime, generate, generate_structured
from genruntime.version import __version__

__all__ = [
    "configure",
    "generate",
    "generate_structured",
    "GenRuntime",
    "GenRuntimeResponse",
    "GenRuntimeStructuredResponse",
    "ConfigError",
    "GenRuntimeError",
    "ValidationError",
    "__version__",
]

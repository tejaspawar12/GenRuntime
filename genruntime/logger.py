"""
Structured logging: JSON lines to stdout (Docker/K8s friendly).
No PII by default (prompt length or hash, not full prompt).
"""

import json
import sys
from typing import Any

from genruntime.models import GenRuntimeMeta


def log_request(
    meta: GenRuntimeMeta,
    *,
    prompt_length: int | None = None,
    response_length: int | None = None,
    extra: dict[str, Any] | None = None,
) -> None:
    """
    Log one request as a single JSON line to stdout.
    Every log line uses the same schema (meta fields + optional lengths).
    """
    payload: dict[str, Any] = meta.model_dump(mode="json")
    if prompt_length is not None:
        payload["prompt_length"] = prompt_length
    if response_length is not None:
        payload["response_length"] = response_length
    if extra:
        payload["extra"] = extra
    line = json.dumps(payload, ensure_ascii=False) + "\n"
    sys.stdout.write(line)
    sys.stdout.flush()

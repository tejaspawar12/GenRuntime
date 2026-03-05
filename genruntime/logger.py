"""
Structured logging: JSON lines to stdout (Docker/K8s friendly).
Privacy-safe by default: log prompt_length and prompt_hash, not full prompt.
Set GENRUNTIME_LOG_PROMPTS=true to include full prompt (debug only).
"""

import hashlib
import json
import os
import sys
from typing import Any

from genruntime.models import GenRuntimeMeta


def _log_prompts_enabled() -> bool:
    return os.environ.get("GENRUNTIME_LOG_PROMPTS", "").strip().lower() in ("1", "true", "yes")


def log_request(
    meta: GenRuntimeMeta,
    *,
    prompt_length: int | None = None,
    response_length: int | None = None,
    prompt: str | None = None,
    schema_hash: str | None = None,
    extra: dict[str, Any] | None = None,
) -> None:
    """
    Log one request as a single JSON line to stdout.
    Privacy-safe: by default only prompt_length and prompt_hash (if prompt given).
    Set GENRUNTIME_LOG_PROMPTS=true to include full prompt in extra (debug only).
    """
    payload: dict[str, Any] = meta.model_dump(mode="json")
    if prompt_length is not None:
        payload["prompt_length"] = prompt_length
    if response_length is not None:
        payload["response_length"] = response_length
    if prompt is not None:
        if _log_prompts_enabled():
            if extra is None:
                extra = {}
            extra = {**extra, "prompt": prompt}
        else:
            payload["prompt_hash"] = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:16]
    if schema_hash is not None:
        payload["schema_hash"] = schema_hash
    if extra:
        payload["extra"] = extra
    line = json.dumps(payload, ensure_ascii=False) + "\n"
    sys.stdout.write(line)
    sys.stdout.flush()

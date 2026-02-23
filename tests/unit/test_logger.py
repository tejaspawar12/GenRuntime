"""Unit tests for logger."""

import json

import pytest

from genruntime.logger import log_request
from genruntime.models import GenRuntimeMeta


def test_log_request_emits_json_line(capsys: pytest.CaptureFixture[str]) -> None:
    """log_request writes one JSON line to stdout with meta fields."""
    meta = GenRuntimeMeta(model="test", provider="mock", request_id="req-1", latency_ms=10.0)
    log_request(meta)
    out, _ = capsys.readouterr()
    line = out.strip()
    assert line
    parsed = json.loads(line)
    assert parsed["model"] == "test"
    assert parsed["provider"] == "mock"
    assert parsed["request_id"] == "req-1"
    assert parsed["latency_ms"] == 10.0


def test_log_request_with_lengths(capsys: pytest.CaptureFixture[str]) -> None:
    """log_request can include prompt_length and response_length."""
    meta = GenRuntimeMeta(model="m", provider="mock")
    log_request(meta, prompt_length=5, response_length=20)
    parsed = json.loads(capsys.readouterr().out.strip())
    assert parsed["prompt_length"] == 5
    assert parsed["response_length"] == 20

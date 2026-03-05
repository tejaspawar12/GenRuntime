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


def test_log_request_prompt_hash_when_prompt_given_no_env(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """By default prompt is not logged; prompt_hash is when prompt= is given."""
    monkeypatch.delenv("GENRUNTIME_LOG_PROMPTS", raising=False)
    meta = GenRuntimeMeta(model="m", provider="mock")
    log_request(meta, prompt="secret input")
    parsed = json.loads(capsys.readouterr().out.strip())
    assert "prompt_hash" in parsed
    assert "prompt" not in parsed or parsed.get("prompt") != "secret input"
    if "extra" in parsed:
        assert "secret" not in str(parsed["extra"])


def test_log_request_prompt_in_extra_when_flag_set(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """When GENRUNTIME_LOG_PROMPTS=true, prompt appears in extra."""
    monkeypatch.setenv("GENRUNTIME_LOG_PROMPTS", "true")
    meta = GenRuntimeMeta(model="m", provider="mock")
    log_request(meta, prompt="debug me")
    parsed = json.loads(capsys.readouterr().out.strip())
    assert parsed.get("extra", {}).get("prompt") == "debug me"

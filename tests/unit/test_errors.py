"""Unit tests for GenRuntime errors."""

import pytest

from genruntime.errors import GenRuntimeError, ValidationError, ProviderError


def test_gen_runtime_error_message_and_cause() -> None:
    err = GenRuntimeError("something failed", cause=ValueError("inner"))
    assert str(err) == "something failed"
    assert err.cause is not None
    assert isinstance(err.cause, ValueError)


def test_validation_error_is_gen_runtime_error() -> None:
    err = ValidationError("invalid schema")
    assert isinstance(err, GenRuntimeError)
    assert "invalid schema" in str(err)


def test_provider_error_is_gen_runtime_error() -> None:
    err = ProviderError("rate limit")
    assert isinstance(err, GenRuntimeError)
    assert "rate limit" in str(err)


def test_provider_error_retryable_default_true() -> None:
    err = ProviderError("transient")
    assert err.retryable is True


def test_provider_error_retryable_false() -> None:
    err = ProviderError("auth failed", retryable=False)
    assert err.retryable is False

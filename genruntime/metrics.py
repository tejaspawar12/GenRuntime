"""
Prometheus metrics for GenRuntime. Optional observability.
"""

from prometheus_client import Counter, Histogram, generate_latest

REQUEST_COUNT = Counter(
    "genruntime_requests_total",
    "Total inference requests",
    ["model", "status"],
)
REQUEST_LATENCY = Histogram(
    "genruntime_request_latency_seconds",
    "Request latency in seconds",
    ["model"],
)
ERROR_COUNT = Counter(
    "genruntime_errors_total",
    "Total inference errors",
    ["model"],
)


def record_success(model: str, latency_seconds: float) -> None:
    """Record a successful request."""
    REQUEST_COUNT.labels(model=model, status="success").inc()
    REQUEST_LATENCY.labels(model=model).observe(latency_seconds)


def record_error(model: str) -> None:
    """Record a failed request."""
    REQUEST_COUNT.labels(model=model, status="error").inc()
    ERROR_COUNT.labels(model=model).inc()


def get_metrics() -> bytes:
    """Return Prometheus text format."""
    return generate_latest()

# Changelog

All notable changes to GenRuntime are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [Unreleased]

(No changes yet.)

---

## [0.6.0] — Self-hosted / local models (Phase 8)

### Added

- **OpenAI-compatible provider** — Use any server that exposes OpenAI-style `POST /v1/chat/completions` (LM Studio, vLLM, Ollama, gateways). Set `GENRUNTIME_PROVIDER=openai_compatible`, `GENRUNTIME_BASE_URL` (e.g. `http://localhost:1234/v1`), and `GENRUNTIME_MODEL`. Optional: `GENRUNTIME_API_KEY`, `GENRUNTIME_HEADERS_JSON`. Same retries, logging, and schema validation as other providers.
- **Config** — `ProviderKind` includes `openai_compatible`; validated only when explicitly set (no auto-detect). `GET /ready` returns 200 when openai_compatible is configured with base URL and model; 503 when base URL or model missing.
- **Examples** — `examples/local_models/` with LM Studio quickstart, `demo_generate.py`, `demo_structured.py`, and `schema.py`.
- **README** — Self-hosted / local models section; Configuration table updated with `GENRUNTIME_BASE_URL`, `GENRUNTIME_API_KEY`, `GENRUNTIME_HEADERS_JSON`; Troubleshooting for openai_compatible.
- **Dependency** — `httpx` added to main dependencies for the OpenAI-compatible HTTP client.

### Changed

- Version set to 0.6.0.

---

## [0.5.0] — Stability & Production Hardening (Phase 7)

### Added

- **Strict config validation** — `Config.from_env()` validates on load and raises **ConfigError** for invalid or missing config: unsupported provider, missing API key for selected provider, missing `GENRUNTIME_MODEL` for anthropic/openai, invalid timeout (≤ 0) or max_retries (&lt; 0).
- **No default model for real providers** — Anthropic and OpenAI require `GENRUNTIME_MODEL` or `model=`; mock provider keeps default `mock-model` for zero-config tryout.
- **Error taxonomy** — **ConfigError**, **TransientProviderError**, **TimeoutError** added under `GenRuntimeError`; **ConfigError** exported in public API.
- **Privacy-safe logging** — Logs include `prompt_hash` (when prompt is available) and never full prompt by default. Set `GENRUNTIME_LOG_PROMPTS=true` to include full prompt (debug only).
- **genruntime_version in metadata** — Every `GenRuntimeMeta` and response can include `genruntime_version` (from `genruntime.version.__version__`).
- **Structured API error format** — FastAPI returns `{"error": {"type": "config_error"|"validation_error"|"provider_error", "message": "...", "request_id": "..."}}` for GenRuntime errors; no raw stack traces.
- **README** — Configuration (env vars, provider setup), Troubleshooting (common ConfigErrors), Logging and privacy (`GENRUNTIME_LOG_PROMPTS`, prompt_hash).

### Changed

- **Config** — Default model only for mock (`DEFAULT_MODEL_MOCK`); anthropic/openai require explicit model. Validation is fail-fast.
- **GET /ready** — Uses `Config.from_env()`; ConfigError returns 503 with reason.
- **Public API** — `ConfigError` added to exports; package version in `genruntime.version.__version__` and `genruntime.__version__`.
- Version set to 0.5.0.

---

## [0.4.0] — Multi-provider (Phase 5)

### Added

- **OpenAI provider** — Second provider alongside Anthropic and mock. Uses OpenAI Chat Completions API; reads `OPENAI_API_KEY` from env; fails fast if missing when provider is `openai`. Same interface as other providers (retries, metadata, timeout, max_tokens).
- **Config** — `GENRUNTIME_PROVIDER` now accepts `openai`. Default provider order: `anthropic` if `ANTHROPIC_API_KEY` set, else `openai` if `OPENAI_API_KEY` set, else `mock`. `GENRUNTIME_MODEL` is used for the selected provider (e.g. `gpt-4o-mini` for OpenAI).
- **GET /ready** — Returns 503 when provider is `openai` and `OPENAI_API_KEY` is not set.
- **Docs** — README Configuration table updated with `OPENAI_API_KEY` and multi-provider description.

### Changed

- Version set to 0.4.0 for Phase 5 release.

---

## [0.3.0] — Quality + CI (Phase 4)

### Added

- **GitHub Actions CI** — On push/PR to main/master: run unit and integration tests (Python 3.10, 3.11, 3.12), import check (`python -c "import genruntime"`), and `ruff check .`.
- **README** — “Why GenRuntime” (problem/solution), features table, basic + structured example usage, **Public API** table (all 8 items with one-line descriptions), Development section (run tests, lint). Optional CI badge.
- **Unit test** — `generate_structured` raises `ValidationError` when validation fails on both attempt and retry.

### Changed

- Version set to 0.3.0 for Phase 4 release.

---

## [0.2.0] — Observability (Phase 3)

### Added

- **request_id** on every request/response and in all log lines for tracing.
- **Structured logging** with optional `error_type` on failure (in addition to `request_id`, `model`, `latency_ms`, `input_tokens`, `output_tokens`, `status`).
- **GET /ready** — Readiness probe: checks that config is valid and required env (e.g. `ANTHROPIC_API_KEY`) is set for the selected provider. Does not ping the provider. Returns 200 if ready, 503 if not.
- **GET /metrics** — Prometheus metrics: `genruntime_requests_total` (counter by model, status), `genruntime_request_latency_seconds` (histogram by model), `genruntime_errors_total` (counter by model).
- **Configuration** — All options documented in README (env vars and `configure()`).

### Changed

- Failure log lines now include `error_type` (exception class name) in `extra` for easier debugging.

---

## [0.1.0] — Initial release (Phases 1–2)

### Added

- Library API: `generate`, `generate_structured`, `configure`, `GenRuntime`, `GenRuntimeResponse`, `GenRuntimeStructuredResponse`, `GenRuntimeError`, `ValidationError`.
- Providers: mock (deterministic) and Anthropic Claude (Messages API).
- Retries with exponential backoff; configurable timeout and max retries.
- Structured JSON logging to stdout (prompt_length, response_length, meta).
- FastAPI service: **POST /generate**, **GET /health**.
- Docker and docker-compose for running the API.
- Config from env: `ANTHROPIC_API_KEY`, `GENRUNTIME_MODEL`, `GENRUNTIME_TIMEOUT`, `GENRUNTIME_MAX_RETRIES`, `GENRUNTIME_PROVIDER`.

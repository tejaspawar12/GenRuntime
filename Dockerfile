# GenRuntime API — Phase 2. Build and run with ANTHROPIC_API_KEY via env.
FROM python:3.10-slim

WORKDIR /app

COPY pyproject.toml README.md ./
COPY genruntime genruntime/
COPY api api/

RUN pip install --no-cache-dir .

EXPOSE 8000

# User must pass ANTHROPIC_API_KEY (e.g. docker run -e ANTHROPIC_API_KEY=...)
# Or use GENRUNTIME_PROVIDER=mock for no key.
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]

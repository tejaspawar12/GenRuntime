# Local models (OpenAI-compatible)

Use GenRuntime with any server that exposes **OpenAI-style** `POST /v1/chat/completions`: [LM Studio](https://lmstudio.ai/), [vLLM](https://docs.vllm.ai/), Ollama (OpenAI-compatible mode), etc.

## LM Studio quickstart

1. **Install and open LM Studio.** Load a model (e.g. a Llama or Mistral variant) and start the **Local Server** (often at `http://localhost:1234`).
2. **Set env and run:**

   ```bash
   # Windows (PowerShell)
   $env:GENRUNTIME_PROVIDER = "openai_compatible"
   $env:GENRUNTIME_BASE_URL = "http://localhost:1234/v1"
   $env:GENRUNTIME_MODEL = "your-model-name"   # exact name shown in LM Studio
   python demo_generate.py
   ```

   On macOS/Linux:

   ```bash
   export GENRUNTIME_PROVIDER=openai_compatible
   export GENRUNTIME_BASE_URL=http://localhost:1234/v1
   export GENRUNTIME_MODEL=your-model-name
   python demo_generate.py
   ```

3. Use the same env when calling GenRuntime from your own code or when running the API (e.g. Docker) so that `POST /generate` uses your local server.

## Scripts

- **demo_generate.py** — simple `generate()` call.
- **demo_structured.py** — `generate_structured()` with a Pydantic schema (see `schema.py`).

Run from this directory (or add the project root to `PYTHONPATH`) after `pip install -e .` from the GenRuntime root.

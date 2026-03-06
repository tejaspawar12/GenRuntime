"""
Demo: generate() with an OpenAI-compatible local server (LM Studio, vLLM, etc.).

Set before running:
  GENRUNTIME_PROVIDER=openai_compatible
  GENRUNTIME_BASE_URL=http://localhost:1234/v1
  GENRUNTIME_MODEL=<your-model-name>
"""

from genruntime import generate


def main() -> None:
    response = generate("Say hello in one short sentence.")
    print("Response:", response.text)
    print("Meta:", response.meta.model_dump())


if __name__ == "__main__":
    main()

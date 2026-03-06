"""
Demo: generate_structured() with an OpenAI-compatible local server.

Uses schema.Summary. Set env as in demo_generate.py:
  GENRUNTIME_PROVIDER=openai_compatible
  GENRUNTIME_BASE_URL=http://localhost:1234/v1
  GENRUNTIME_MODEL=<your-model-name>
"""

from genruntime import generate_structured

from schema import Summary


def main() -> None:
    result = generate_structured(
        "In one sentence each: topic and summary for 'machine learning'.",
        schema=Summary,
    )
    print("Parsed:", result.parsed.model_dump())
    print("Meta:", result.meta.model_dump())


if __name__ == "__main__":
    main()

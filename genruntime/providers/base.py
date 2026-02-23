"""
Abstract provider interface for GenRuntime.

Submit prompt, return response text + metadata. All providers (mock, anthropic, openai)
must implement this interface and return metadata that fits GenRuntimeMeta.
"""

from abc import ABC, abstractmethod
from typing import Any

from genruntime.models import GenRuntimeMeta


class BaseProvider(ABC):
    """
    Submit prompt, return response text + metadata.
    Providers must return metadata that can be validated into GenRuntimeMeta.
    """

    @abstractmethod
    def generate(
        self,
        prompt: str,
        model: str,
        **kwargs: Any,
    ) -> tuple[str, GenRuntimeMeta]:
        """
        Run inference and return (text, metadata).

        Args:
            prompt: User prompt.
            model: Model identifier (e.g. claude-3-haiku-20240307).
            **kwargs: Optional timeout, max_tokens, etc.

        Returns:
            Tuple of (response_text, GenRuntimeMeta).
        """
        ...

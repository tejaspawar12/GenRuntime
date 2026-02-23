"""
Schema validation: parse response text (e.g. JSON) and validate with Pydantic.
"""

import json
from typing import TypeVar

from pydantic import BaseModel
from pydantic import ValidationError as PydanticValidationError

from genruntime.errors import ValidationError as GenRuntimeValidationError

T = TypeVar("T", bound=BaseModel)


def validate(text: str, schema: type[T]) -> T:
    """
    Parse text as JSON and validate with the given Pydantic model.
    Returns the parsed model instance.
    Raises ValidationError on parse or validation failure.
    """
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise GenRuntimeValidationError(f"Response is not valid JSON: {e}") from e
    try:
        return schema.model_validate(data)
    except PydanticValidationError as e:
        raise GenRuntimeValidationError(f"Schema validation failed: {e}") from e

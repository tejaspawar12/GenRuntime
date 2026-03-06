"""Pydantic schema used by demo_structured.py."""

from pydantic import BaseModel


class Summary(BaseModel):
    """Expected JSON shape for a short summary."""

    topic: str
    summary: str

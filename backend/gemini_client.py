"""Shared Gemini client and model configuration helpers."""

import os
from typing import Optional


def is_vertexai_enabled() -> bool:
    """Return True when GOOGLE_GENAI_USE_VERTEXAI is set to 'true'."""
    return os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").strip().lower() == "true"


def get_gemini_model() -> str:
    """Return the Gemini model name from GEMINI_MODEL, defaulting to gemini-3.5-flash."""
    return os.getenv("GEMINI_MODEL", "").strip() or "gemini-3.5-flash"


def is_gemini_configured() -> bool:
    """Return True if Vertex AI mode or GEMINI_API_KEY is configured."""
    return is_vertexai_enabled() or bool(os.getenv("GEMINI_API_KEY"))


def create_gemini_client(api_key: Optional[str] = None):
    """Create a google.genai.Client using Vertex AI ADC or GEMINI_API_KEY."""
    from google import genai

    if is_vertexai_enabled():
        return genai.Client()
    key = api_key if api_key is not None else os.getenv("GEMINI_API_KEY")
    return genai.Client(api_key=key)

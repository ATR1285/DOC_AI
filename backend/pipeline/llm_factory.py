"""
LLM Factory — updated for langchain-groq 0.2 / langchain-core 0.3.
"""
from __future__ import annotations

from functools import lru_cache

from config import settings


@lru_cache(maxsize=2)
def get_llm(temperature: float = 0.0, fallback: bool = False):
    """Return a cached LLM instance (Groq or Gemini)."""
    provider = settings.llm_provider.lower()

    if provider == "groq" and not fallback:
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=settings.groq_model,
            api_key=settings.groq_api_key,
            temperature=temperature,
        )

    # Gemini / fallback
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.google_api_key,
            temperature=temperature,
        )
    except Exception:
        # Last resort: return Groq even if provider != groq
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=settings.groq_model,
            api_key=settings.groq_api_key,
            temperature=temperature,
        )


def get_fallback_llm():
    return get_llm(temperature=0.0, fallback=True)

"""Shared helpers for initializing chat models."""

from langchain_openai import ChatOpenAI

from .settings import get_settings


def build_chat_llm(*, temperature: float) -> ChatOpenAI:
    """Create a ChatOpenAI client with optional custom base URL support."""
    settings = get_settings()
    llm_kwargs = {
        "model": settings.openai_model,
        "api_key": settings.openai_api_key,
        "temperature": temperature,
    }
    if settings.openai_base_url:
        llm_kwargs["base_url"] = settings.openai_base_url

    return ChatOpenAI(**llm_kwargs)

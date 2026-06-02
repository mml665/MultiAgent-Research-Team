"""LLM configuration - supplier agnostic via OpenAI-compatible interface."""

import os
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()


def get_llm(
    model: str | None = None,
    temperature: float = 0,
    timeout: int = 60,
    **kwargs,
) -> ChatOpenAI:
    """Create an LLM instance from environment variables.

    Switch suppliers by changing .env:
        LLM_API_KEY, LLM_BASE_URL, LLM_MODEL
    """
    return ChatOpenAI(
        api_key=os.getenv("LLM_API_KEY"),
        base_url=os.getenv("LLM_BASE_URL"),
        model=model or os.getenv("LLM_MODEL", "qwen3.6-plus"),
        temperature=temperature,
        timeout=timeout,
        **kwargs,
    )

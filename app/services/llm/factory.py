import logging

from app.config import Settings
from app.services.llm.base import LLMProvider
from app.services.llm.providers import FakeLLMProvider, OpenAILLMProvider

logger = logging.getLogger(__name__)


def build_llm_provider(settings: Settings) -> LLMProvider:
    provider = settings.llm_provider.strip().lower() if settings.llm_provider else None

    if provider == "openai":
        return OpenAILLMProvider(settings)

    if provider == "fake":
        return FakeLLMProvider()

    if provider:
        raise ValueError(f"Unsupported LLM_PROVIDER={settings.llm_provider!r}")

    if settings.openai_api_key:
        return OpenAILLMProvider(settings)

    logger.warning("No LLM provider configured; falling back to fake LLM provider.")
    return FakeLLMProvider()

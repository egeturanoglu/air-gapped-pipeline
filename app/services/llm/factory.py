from app.config import Settings
from app.services.llm.base import LLMProvider
from app.services.llm.providers import FakeLLMProvider, OpenAILLMProvider


def build_llm_provider(settings: Settings) -> LLMProvider:
    if settings.llm_provider.lower() == "openai":
        return OpenAILLMProvider(settings)
    return FakeLLMProvider()

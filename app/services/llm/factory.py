from app.config import Settings
from app.services.llm.base import LLMProvider
from app.services.llm.fake import FakeLLMProvider
from app.services.llm.openai_provider import OpenAILLMProvider


def build_llm_provider(settings: Settings) -> LLMProvider:
    if settings.llm_provider.lower() == "openai":
        return OpenAILLMProvider(settings)
    return FakeLLMProvider()


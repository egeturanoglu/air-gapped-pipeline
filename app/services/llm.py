import json
import re
from abc import ABC, abstractmethod

from openai import AsyncOpenAI

from app.config import Settings


AUDIT_PROMPT = (
    "Suggest improvements. Return a JSON object with a key suggestions containing "
    "a list of strings. If no improvements are needed, return an empty list."
)
POLISH_PROMPT = "Apply these suggestions to the text. Return only the improved version."


class LLMProvider(ABC):
    @abstractmethod
    async def audit(self, text: str) -> list[str]:
        pass

    @abstractmethod
    async def polish(self, text: str, suggestions: list[str]) -> str:
        pass


class FakeLLMProvider(LLMProvider):
    async def audit(self, text: str) -> list[str]:
        suggestions: list[str] = []
        stripped = text.strip()

        if not stripped.endswith((".", "!", "?")):
            suggestions.append("End the idea with clear punctuation.")
        if len(stripped.split()) < 12:
            suggestions.append("Add enough detail to make the idea concrete.")
        if "benefit:" not in stripped.lower():
            suggestions.append("State the user benefit explicitly.")

        return suggestions

    async def polish(self, text: str, suggestions: list[str]) -> str:
        polished = normalize_whitespace(text)

        if any("punctuation" in item.lower() for item in suggestions):
            polished = polished.rstrip(".!?") + "."
        if any("concrete" in item.lower() for item in suggestions):
            polished += " It explains the target user, the core workflow, and the expected outcome."
        if any("benefit" in item.lower() for item in suggestions):
            polished += " Benefit: it makes the idea easier to evaluate, prioritize, and turn into a useful product."

        return normalize_whitespace(polished)


class OpenAILLMProvider(LLMProvider):
    def __init__(self, settings: Settings) -> None:
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model

    async def audit(self, text: str) -> list[str]:
        response = await self.client.responses.create(
            model=self.model,
            input=[
                {"role": "system", "content": AUDIT_PROMPT},
                {"role": "user", "content": text},
            ],
        )
        return parse_suggestions(response.output_text)

    async def polish(self, text: str, suggestions: list[str]) -> str:
        response = await self.client.responses.create(
            model=self.model,
            input=[
                {"role": "system", "content": POLISH_PROMPT},
                {
                    "role": "user",
                    "content": json.dumps(
                        {"text": text, "suggestions": suggestions}, ensure_ascii=True
                    ),
                },
            ],
        )
        return normalize_whitespace(response.output_text)


def build_llm_provider(settings: Settings) -> LLMProvider:
    if settings.llm_provider.lower() == "openai":
        return OpenAILLMProvider(settings)
    return FakeLLMProvider()


def parse_suggestions(raw_response: str) -> list[str]:
    try:
        parsed = json.loads(raw_response)
    except json.JSONDecodeError as exc:
        raise ValueError("LLM audit response was not valid JSON") from exc

    suggestions = parsed.get("suggestions")
    if not isinstance(suggestions, list) or not all(
        isinstance(item, str) for item in suggestions
    ):
        raise ValueError("LLM audit response must contain suggestions: list[str]")

    return suggestions


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


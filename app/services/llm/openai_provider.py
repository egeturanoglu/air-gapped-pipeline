import json

from openai import AsyncOpenAI

from app.config import Settings
from app.services.llm.base import LLMProvider
from app.services.llm.prompts import AUDIT_PROMPT, POLISH_PROMPT
from app.services.llm.utils import normalize_whitespace, parse_suggestions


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


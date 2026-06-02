from app.services.llm.base import LLMProvider
from app.services.llm.utils import normalize_whitespace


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


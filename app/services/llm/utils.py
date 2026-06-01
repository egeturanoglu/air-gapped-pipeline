import json
import re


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


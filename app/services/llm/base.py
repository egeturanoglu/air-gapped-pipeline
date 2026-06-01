from abc import ABC, abstractmethod


class LLMProvider(ABC):
    @abstractmethod
    async def audit(self, text: str) -> list[str]:
        pass

    @abstractmethod
    async def polish(self, text: str, suggestions: list[str]) -> str:
        pass


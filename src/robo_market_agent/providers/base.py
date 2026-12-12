"""
Abstract Base LLM Provider definition for robo_market_agent.
All concrete LLM providers (OpenAI, Anthropic, Gemini, Ollama, Mock) must inherit from BaseLLMProvider.
"""

from abc import ABC, abstractmethod
from collections.abc import Generator, Iterator
import json
from typing import Type, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class BaseLLMProvider(ABC):
    """
    Abstract LLM Provider interface.
    Decouples robo_market_agent from any specific LLM SDK or vendor.
    """

    @abstractmethod
    def generate_structured(self, prompt: str, response_model: Type[T], system_prompt: str = "") -> T:
        """
        Generate structured output conforming to a Pydantic model schema.

        Args:
            prompt: User/Task prompt
            response_model: Pydantic model class to parse into
            system_prompt: Optional system instructions

        Returns:
            An instance of response_model populated by the LLM.
        """
        pass

    @abstractmethod
    def generate_text(self, prompt: str, system_prompt: str = "") -> str:
        """
        Generate plain text response from the LLM.
        """
        pass

    def stream_text(self, prompt: str, system_prompt: str = "") -> Iterator[str]:
        """Yield provider text deltas. Providers without live streaming may yield once."""
        yield self.generate_text(prompt, system_prompt)

    def stream_structured(self, prompt: str, response_model: Type[T], system_prompt: str = "") -> Generator[str, None, T]:
        """Yield JSON deltas and return the validated model after the stream ends."""
        if type(self).stream_text is BaseLLMProvider.stream_text:
            return self.generate_structured(prompt, response_model, system_prompt)

        prompt = f"{prompt}\n\nReturn only JSON matching this schema:\n{json.dumps(response_model.model_json_schema())}"
        parts = []
        stream = iter(self.stream_text(prompt, system_prompt))
        try:
            for delta in stream:
                parts.append(delta)
                yield delta
        finally:
            close = getattr(stream, "close", None)
            if close:
                close()
        content = "".join(parts).strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        return response_model.model_validate_json(content)

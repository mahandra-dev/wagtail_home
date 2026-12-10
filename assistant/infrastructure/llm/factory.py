"""Composition helpers: build the real suggester from `LLM_*` settings."""

from assistant.infrastructure.llm.client import ChatClient
from assistant.infrastructure.llm.settings import LLMSettings
from assistant.infrastructure.llm.suggester import OpenAICompatSuggester
from assistant.infrastructure.llm.tools import default_registry


def build_suggester(settings: LLMSettings | None = None) -> OpenAICompatSuggester:
    settings = settings or LLMSettings()
    return OpenAICompatSuggester(
        ChatClient(settings),
        default_registry(),
        max_tool_rounds=settings.max_tool_rounds,
    )

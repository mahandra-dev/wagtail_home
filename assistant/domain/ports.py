"""Ports: the only way the application reaches an AI model.

Adapters live in `assistant.infrastructure`: `FakeMenuSuggester` for tests and
`OpenAICompatSuggester` (OpenAI / Ollama via an OpenAI-compatible API).
"""

from collections.abc import Iterator
from typing import Protocol

from assistant.domain.models import SuggestionEvent, SuggestionRequest


class MenuSuggesterPort(Protocol):
    def stream(self, request: SuggestionRequest) -> Iterator[SuggestionEvent]:
        """Stream progress events for `request.menu_slug`, ending with one `done` event.

        The suggestion in `done` is untrusted: callers must run the guardrail on it.
        Failures are raised as `assistant.domain.errors.LLMError` subclasses.
        """
        ...

"""Ports: the only way the application reaches an AI model.

Adapters live in `assistant.infrastructure` (a fake today, an LLM client in week 3).
"""

from typing import Protocol

from assistant.domain.models import MenuSuggestion, SuggestionRequest


class MenuSuggesterPort(Protocol):
    def suggest(self, request: SuggestionRequest) -> MenuSuggestion:
        """Propose menu items for `request.menu_slug`. The output is untrusted."""
        ...

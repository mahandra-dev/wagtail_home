"""Fake suggester for tests and offline runs: returns a scripted suggestion."""

from assistant.domain.models import MenuSuggestion, SuggestionRequest


class FakeMenuSuggester:
    """Implements `MenuSuggesterPort`; records every request it receives."""

    def __init__(self, response: MenuSuggestion):
        self.response = response
        self.requests: list[SuggestionRequest] = []

    def suggest(self, request: SuggestionRequest) -> MenuSuggestion:
        self.requests.append(request)
        return self.response

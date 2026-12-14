"""Fake suggester for tests and offline runs: streams a scripted suggestion."""

from collections.abc import Iterator

from assistant.domain.models import MenuSuggestion, SuggestionEvent, SuggestionRequest


class FakeMenuSuggester:
    """Implements `MenuSuggesterPort`; records every request it receives."""

    def __init__(self, response: MenuSuggestion, events: tuple[SuggestionEvent, ...] = ()):
        self.response = response
        self.events = events
        self.requests: list[SuggestionRequest] = []

    def stream(self, request: SuggestionRequest) -> Iterator[SuggestionEvent]:
        self.requests.append(request)
        yield from self.events
        yield SuggestionEvent("done", suggestion=self.response)

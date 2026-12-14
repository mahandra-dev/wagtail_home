"""Use case: ask the suggester for a menu and accept only output that passes the guardrail."""

from collections.abc import Iterator, Sequence

from assistant.domain.errors import LLMContractError
from assistant.domain.guards import validate_suggestion
from assistant.domain.models import MenuSuggestion, PageNode, SuggestionEvent, SuggestionRequest
from assistant.domain.ports import MenuSuggesterPort


def stream_menu_suggestion(
    menu_slug: str,
    pages: Sequence[PageNode],
    suggester: MenuSuggesterPort,
    current_page_ids: frozenset[int] = frozenset(),
) -> Iterator[SuggestionEvent]:
    """Relay progress events; the final `done` event carries a guardrail-validated suggestion.

    Raises `SuggestionRejected` if the result breaks a guardrail and `LLMError` subclasses
    if the model fails.
    """
    request = SuggestionRequest(
        menu_slug=menu_slug, pages=tuple(pages), current_page_ids=current_page_ids
    )
    for event in suggester.stream(request):
        if event.kind != "done":
            yield event
            continue
        if event.suggestion is None:
            raise LLMContractError("no_result", "The suggester finished without a suggestion.")
        validated = validate_suggestion(event.suggestion, request.pages, current_page_ids)
        yield SuggestionEvent("done", data=event.data, suggestion=validated)
        return
    raise LLMContractError("no_result", "The suggester stream ended without a `done` event.")


def suggest_menu(
    menu_slug: str,
    pages: Sequence[PageNode],
    suggester: MenuSuggesterPort,
    current_page_ids: frozenset[int] = frozenset(),
) -> MenuSuggestion:
    """Non-streaming variant: the validated suggestion only."""
    for event in stream_menu_suggestion(menu_slug, pages, suggester, current_page_ids):
        if event.kind == "done" and event.suggestion is not None:
            return event.suggestion
    raise LLMContractError("no_result", "No suggestion was produced.")  # pragma: no cover

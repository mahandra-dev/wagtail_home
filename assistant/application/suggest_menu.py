"""Use case: ask the suggester for a menu and accept only output that passes the guardrail."""

from collections.abc import Sequence

from assistant.domain.guards import validate_suggestion
from assistant.domain.models import MenuSuggestion, PageNode, SuggestionRequest
from assistant.domain.ports import MenuSuggesterPort


def suggest_menu(
    menu_slug: str, pages: Sequence[PageNode], suggester: MenuSuggesterPort
) -> MenuSuggestion:
    """Return a validated suggestion for `menu_slug`; raises `SuggestionRejected` otherwise."""
    request = SuggestionRequest(menu_slug=menu_slug, pages=tuple(pages))
    return validate_suggestion(suggester.suggest(request), request.pages)

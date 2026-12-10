"""Guardrail for assistant output: a suggestion is untrusted until it passes here.

Rules (docs/security/threat-model.md):
- internal pages only: any URL is rejected, so a suggestion cannot become an exfiltration
  link (LLM02 / Lethal Trifecta: the external-communication leg is cut);
- every page must exist in the snapshot and be live with `show_in_menus` (no leaking of
  draft or hidden pages);
- one nesting level, no duplicate pages, a visible title of bounded length;
- hard size limits on items and reasoning (LLM10: unbounded consumption).
"""

from collections.abc import Iterable
from dataclasses import replace

from assistant.domain.errors import SuggestionRejected
from assistant.domain.models import MenuSuggestion, PageNode, SuggestedItem
from navigation.text import normalize_link_title

MAX_TOP_LEVEL_ITEMS = 8
MAX_CHILDREN_PER_ITEM = 8
MAX_TITLE_LENGTH = 60
MAX_REASONING_LENGTH = 1000


def _check_item(item: SuggestedItem, pages: dict[int, PageNode], seen: set[int]) -> SuggestedItem:
    if item.url is not None:
        raise SuggestionRejected("external_url", "Suggestions may only link to internal pages.")
    if item.page_id is None:
        raise SuggestionRejected("missing_page", "Every suggested item must reference a page.")
    page = pages.get(item.page_id)
    if page is None:
        raise SuggestionRejected("unknown_page", f"Page {item.page_id} does not exist.")
    if not (page.live and page.show_in_menus):
        raise SuggestionRejected("hidden_page", f"Page {item.page_id} is not live or not in menus.")
    if item.page_id in seen:
        raise SuggestionRejected("duplicate_page", f"Page {item.page_id} is suggested twice.")
    seen.add(item.page_id)

    title = normalize_link_title(item.title)
    if not title:
        raise SuggestionRejected("empty_title", "A title needs at least one visible character.")
    if len(title) > MAX_TITLE_LENGTH:
        raise SuggestionRejected("title_too_long", f"Titles are limited to {MAX_TITLE_LENGTH}.")
    return replace(item, title=title)


def _check_count(items: Iterable[SuggestedItem], limit: int) -> None:
    if len(tuple(items)) > limit:
        raise SuggestionRejected("too_many_items", f"At most {limit} items per level.")


def validate_suggestion(suggestion: MenuSuggestion, pages: Iterable[PageNode]) -> MenuSuggestion:
    """Return a normalized copy of `suggestion` or raise `SuggestionRejected`."""
    if len(suggestion.reasoning) > MAX_REASONING_LENGTH:
        raise SuggestionRejected("reasoning_too_long", "Reasoning is too long.")
    _check_count(suggestion.items, MAX_TOP_LEVEL_ITEMS)

    by_id = {page.page_id: page for page in pages}
    seen: set[int] = set()
    items = []
    for item in suggestion.items:
        _check_count(item.children, MAX_CHILDREN_PER_ITEM)
        children = []
        for child in item.children:
            if child.children:
                raise SuggestionRejected("too_deep", "Menus allow one dropdown level only.")
            children.append(_check_item(child, by_id, seen))
        items.append(replace(_check_item(item, by_id, seen), children=tuple(children)))
    return replace(suggestion, items=tuple(items))

"""Domain DTOs exchanged through the assistant ports. Plain dataclasses, no framework types."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

# What the editor should do with a suggested item, relative to the current menu.
Action = Literal["keep", "add", "rename"]

# Progress events of a streamed suggestion, in order: (tool_start, tool_result)* delta* ... done.
EventKind = Literal["tool_start", "tool_result", "delta", "retry", "done"]


@dataclass(frozen=True)
class PageNode:
    """A page the assistant may know about (a snapshot of the Wagtail tree)."""

    page_id: int
    title: str
    live: bool
    show_in_menus: bool
    parent_id: int | None = None


@dataclass(frozen=True)
class SuggestionRequest:
    """What the assistant is asked: propose items for menu `menu_slug` from `pages`.

    `current_page_ids` are the pages already linked from that menu (both levels).
    """

    menu_slug: str
    pages: tuple[PageNode, ...]
    current_page_ids: frozenset[int] = frozenset()


@dataclass(frozen=True)
class SuggestedItem:
    """One proposed menu entry.

    `url` exists because menus support external links, but assistant suggestions must not
    use it: the guardrail rejects any URL (see docs/security/threat-model.md).
    """

    title: str
    page_id: int | None = None
    url: str | None = None
    children: tuple[SuggestedItem, ...] = ()
    action: Action = "add"


@dataclass(frozen=True)
class MenuSuggestion:
    items: tuple[SuggestedItem, ...]
    reasoning: str = ""
    confidence: float = 1.0


@dataclass(frozen=True)
class SuggestionEvent:
    """A streamed progress event; the final `done` event carries the suggestion."""

    kind: EventKind
    data: dict[str, Any] = field(default_factory=dict)
    suggestion: MenuSuggestion | None = None

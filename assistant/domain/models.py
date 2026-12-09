"""Domain DTOs exchanged through the assistant ports. Plain dataclasses, no framework types."""

from __future__ import annotations

from dataclasses import dataclass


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
    """What the assistant is asked: propose items for menu `menu_slug` from `pages`."""

    menu_slug: str
    pages: tuple[PageNode, ...]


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


@dataclass(frozen=True)
class MenuSuggestion:
    items: tuple[SuggestedItem, ...]
    reasoning: str = ""

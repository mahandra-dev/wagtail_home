"""Navigation service: the public entry point for building menus.

All menu rules live here (visibility, one nesting level, active state), so any caller —
the `{% menu %}` template tag today, an API or MCP server later — gets the same result.
This module must not depend on `django.template`. Contract: docs/specs/01-core-module.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from navigation.models import LinkFields, Menu

if TYPE_CHECKING:
    from django.http import HttpRequest
    from wagtail.models import Page


@dataclass
class NavLink:
    title: str
    url: str
    open_in_new_tab: bool = False
    is_current: bool = False  # this exact page is being viewed
    is_ancestor: bool = False  # the viewed page lives below this one
    children: list[NavLink] = field(default_factory=list)

    @property
    def is_active(self) -> bool:
        return self.is_current or self.is_ancestor

    @property
    def aria_current(self) -> str | None:
        """'page' for the current page, 'true' for the active section, else None."""
        if self.is_current:
            return "page"
        if self.is_ancestor:
            return "true"
        return None


def _build_link(
    item: LinkFields, current_page: Page | None, request: HttpRequest | None
) -> NavLink:
    link = NavLink(
        title=item.title,
        url=item.get_url(request),
        open_in_new_tab=item.open_in_new_tab,
    )
    target = item.link_page
    if target is not None and current_page is not None:
        if target.pk == current_page.pk:
            link.is_current = True
        # Site roots (depth <= 2) would be an "ancestor" of every page, so they
        # are only highlighted on an exact match.
        elif target.depth > 2 and current_page.path.startswith(target.path):
            link.is_ancestor = True
    return link


def get_menu_links(
    slug: str,
    *,
    current_page: Page | None = None,
    request: HttpRequest | None = None,
) -> list[NavLink]:
    """Return the visible links of menu `slug`, or [] if there is no such menu."""
    menu = (
        Menu.objects.filter(slug=slug)
        .prefetch_related("menu_items__link_page", "menu_items__sub_items__link_page")
        .first()
    )
    if menu is None:
        return []

    links = []
    for item in menu.menu_items.all():
        if not item.is_visible():
            continue
        link = _build_link(item, current_page, request)
        for sub in item.sub_items.all():
            if sub.is_visible():
                link.children.append(_build_link(sub, current_page, request))
        if not link.is_current and any(child.is_active for child in link.children):
            link.is_ancestor = True
        links.append(link)
    return links

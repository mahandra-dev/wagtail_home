"""Adapter: snapshot of the Wagtail page tree as domain `PageNode`s."""

from wagtail.models import Page

from assistant.domain.models import PageNode


def load_page_nodes() -> list[PageNode]:
    """All pages below the tree root (the root itself is never a menu target)."""
    pages = Page.objects.filter(depth__gt=1).order_by("path")
    by_path = {page.path: page.pk for page in pages}
    step = Page.steplen
    return [
        PageNode(
            page_id=page.pk,
            title=page.title,
            live=page.live,
            show_in_menus=page.show_in_menus,
            parent_id=by_path.get(page.path[:-step]),
        )
        for page in pages
    ]

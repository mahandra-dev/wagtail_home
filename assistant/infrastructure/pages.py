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


def list_menu_pages(parent_id: int | None, *, limit: int) -> list[dict] | None:
    """Live, in-menu pages: the site roots (depth 2) or the children of `parent_id`.

    Returns None when `parent_id` is not a live in-menu page. Draft and hidden pages are never
    listed, so they cannot reach the model.
    """
    visible = Page.objects.live().in_menu()
    if parent_id is None:
        depth, pages = 2, visible.filter(depth=2)
        grandchildren = visible.filter(depth=3)
    else:
        parent = visible.filter(pk=parent_id).first()
        if parent is None:
            return None
        depth, pages = parent.depth + 1, visible.child_of(parent)
        grandchildren = visible.filter(depth=parent.depth + 2, path__startswith=parent.path)
    parents_with_children = {
        path[: -Page.steplen] for path in grandchildren.values_list("path", flat=True)
    }
    return [
        {
            "page_id": page.pk,
            "title": page.title,
            "has_children": page.path in parents_with_children,
        }
        for page in pages.filter(depth=depth).order_by("path")[:limit]
    ]

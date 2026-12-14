"""Adapter: the current state of a menu, read from the `navigation` models."""

from navigation.models import Menu


def load_menu_tree(slug: str) -> list[dict] | None:
    """Visible items of menu `slug` (page_id is None for external links); None if no menu."""
    menu = (
        Menu.objects.filter(slug=slug)
        .prefetch_related("menu_items__link_page", "menu_items__sub_items__link_page")
        .first()
    )
    if menu is None:
        return None
    return [
        {
            "page_id": item.link_page_id,
            "title": item.title,
            "children": [
                {"page_id": sub.link_page_id, "title": sub.title}
                for sub in item.sub_items.all()
                if sub.is_visible()
            ],
        }
        for item in menu.menu_items.all()
        if item.is_visible()
    ]


def current_menu_page_ids(slug: str) -> frozenset[int]:
    """IDs of the pages linked from menu `slug`, both levels."""
    ids: set[int] = set()
    for item in load_menu_tree(slug) or []:
        ids.update(c["page_id"] for c in item["children"] if c["page_id"] is not None)
        if item["page_id"] is not None:
            ids.add(item["page_id"])
    return frozenset(ids)

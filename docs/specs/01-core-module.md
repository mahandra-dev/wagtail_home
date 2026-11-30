# Spec 01 — Core module: navigation service

**Track 4 (own project):** extract one isolated module, refactor it, cover it with contracts.

## Problem

Menu logic was split across two apps: data models in `navigation/` and all rendering rules
(visibility, nesting, active state) in a template tag in `core/templatetags/navigation_tags.py`.
The rules were implicit and reachable only from templates, so they could not be reused by an
API, an MCP server or an LLM assistant (roadmap W3–W5).

## Scope

The `navigation` app becomes self-contained: models + service + template adapter.

| File | Role |
| :--- | :--- |
| `navigation/models.py` | Data: `Menu` → `MenuItem` → `SubMenuItem` (unchanged) |
| `navigation/services.py` | **Public entry point** and all menu rules |
| `navigation/templatetags/navigation_tags.py` | `{% menu %}` adapter: context → service → template |
| `tests/contracts/test_navigation_service.py` | Contract tests |

## Contract

### Input

```python
get_menu_links(
    slug: str,                          # Menu.slug, e.g. "main", "footer"
    *,
    current_page: Page | None = None,   # page being viewed; None disables active state
    request: HttpRequest | None = None, # used for site-relative page URLs
) -> list[NavLink]
```

### Output DTO

```python
@dataclass
class NavLink:
    title: str  # link_title → page title → URL
    url: str  # page URL or external URL
    open_in_new_tab: bool = False
    is_current: bool = False  # this exact page is being viewed
    is_ancestor: bool = False  # the viewed page is below this link's page
    children: list[NavLink]  # sub-items; always empty on children (one level)

    is_active: bool  # property: is_current or is_ancestor
    aria_current: str | None  # property: "page" | "true" | None
```

### Behaviour (guaranteed by contract tests)

1. Items are returned in `sort_order`; sub-items become `children` of their parent.
2. Unknown `slug` returns `[]` and never raises.
3. A page link is returned only if the page is `live` **and** `show_in_menus`; external links
   are always returned. Hidden parents hide their children.
4. Nesting is exactly one level: `children[*].children == []`.
5. Active state:
   - link to the current page → `is_current`, `aria_current == "page"`;
   - link to an ancestor of the current page → `is_ancestor`, `aria_current == "true"`;
   - a parent with an active child is an ancestor;
   - site roots (depth ≤ 2) are active only on an exact match;
   - `current_page=None` → nothing is active.
6. Query count is constant: it does not grow with the number of items (no N+1).

### Invalid input (rejected at the model layer, `LinkFields.clean()`)

| Input | Result |
| :--- | :--- |
| both `link_page` and `link_url` | `ValidationError` on `link_page` and `link_url` |
| neither `link_page` nor `link_url` | `ValidationError` on `link_page` and `link_url` |
| `link_url` without `link_title` | `ValidationError` on `link_title` |

## Implementation steps

1. Move `NavLink`, `_build_link` and `get_menu_links` from the template tag into
   `navigation/services.py`; add type hints and a docstring stating the contract.
2. Move the template tag library to `navigation/templatetags/navigation_tags.py` and reduce it
   to an adapter that only reads `page`/`request` from the context and calls the service.
   The library name `navigation_tags` is kept, so templates do not change.
3. Write contract tests for the output DTO, edge cases, invalid input and query count.
4. Keep the existing test suite green without modifying it (proves the refactor is
   behaviour-preserving).

## Constraints

- **No new dependencies**; no third-party menu packages.
- **No logic in templates or in the template tag** — every rule lives in the service.
- **The service must not import from `django.template`**, so it can be reused by non-template
  callers (API, MCP).
- One nesting level is enforced by the schema (`MenuItem` → `SubMenuItem`), no self-referencing FK.
- Validation stays in `LinkFields.clean()` with field-keyed errors.
- `prefetch_related` on items, sub-items and linked pages must be kept.
- Surgical changes: no reformatting of unrelated code; uv only; `make ci` must pass.

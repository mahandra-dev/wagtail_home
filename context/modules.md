# Module Catalog

All major modules, their public APIs and key structures (from AST scan + source review).
Full signatures: [signatures.md](./signatures.md).

## Module: config (`config/`)

### Overview
Django project package. No business logic.

| File | Purpose |
| :--- | :--- |
| `config/settings/base.py` | All shared settings; every environment-specific value comes from `environ.Env` (reads `.env` if present, real env wins). Defines `INSTALLED_APPS`, Postgres via `DATABASE_URL`, email via `EMAIL_URL`, Wagtail search (database backend), docs upload limits, logging. |
| `config/settings/dev.py` | `from .base import *`; `DEBUG` default True, `ALLOWED_HOSTS` default `*`. Used by `manage.py` and pytest. |
| `config/settings/prod.py` | `DEBUG=False`, WhiteNoise middleware + `CompressedManifestStaticFilesStorage`, SSL redirect, HSTS, secure cookies, `X_FRAME_OPTIONS=DENY`. |
| `config/urls.py` | `django-admin/`, `admin/` (Wagtail), `documents/`, static/media in DEBUG, then Wagtail catch-all (must stay last). |
| `config/wsgi.py`, `config/asgi.py` | Standard Django application objects. |

## Module: home (`home/`)

### Overview
Page types and demo-content seeding.

### Exported Classes
| Symbol | Kind | Lines | Description |
| :--- | :--- | :--- | :--- |
| `HomePage` | `Page` | L19-L82 | Site root. `max_count=1`, parent `wagtailcore.Page`, children `StandardPage`/`ContactPage`. Hero fields (`hero_title`, `hero_subtitle`, `hero_image`, `hero_cta_text`, `hero_cta_page`, `hero_cta_url`) + `body` StreamField. |
| `StandardPage` | `Page` | L85-L105 | Generic page; `intro` rich text + `body`. Parents: HomePage, StandardPage; children: StandardPage. |
| `FormField` | `AbstractFormField` | L108-L109 | Form field rows, `ParentalKey` to `ContactPage` (`related_name="form_fields"`). |
| `ContactPage` | `AbstractEmailForm` | L112-L143 | `max_count=1`, parent HomePage, no children. `intro`, `thank_you_text`, email settings (`from_address`, `to_address`, `subject`), `FormSubmissionsPanel`. |

### Public Functions & Methods
- `HomePage.hero_cta_href` (property) → URL of `hero_cta_page`, else `hero_cta_url`, else `""`.
- `HomePage.clean()` → rejects page **and** URL together; rejects `hero_cta_text` without a target.

### Management command: `home/management/commands/seed_site.py`
- `Command.handle(*args, force=False, **options)` — `@transaction.atomic`; idempotent unless `--force`.
- Helpers: `_delete_existing`, `_delete_default_welcome_page(root)`, `_add(parent, page)` (add + publish revision), `_create_pages(root)`, `_configure_site(home)`, `_create_menus()`.
- Module-level StreamField builders: `heading(text, size="h2")`, `paragraph(html)`, `quote(text, attribution="")`, `cta(text, page=None, url="")` — return raw `{"type", "value"}` dicts.

### Internal References
- Imports: `core.blocks` (via models), `navigation.models` (seed).
- Dependent files: `tests/test_pages.py`, `tests/conftest.py` (calls `seed_site`).

## Module: navigation (`navigation/`)

### Overview
Admin-editable menus as Wagtail snippets, the navigation service and the `{% menu %}` adapter. Hub module (imported by 5 files). Nesting is one
level by schema: nested `InlinePanel` (`SubMenuItem` inside `MenuItem`) instead of a
self-referencing FK, so deeper levels or cycles are impossible.

### Exported Classes
| Symbol | Kind | Description |
| :--- | :--- | :--- |
| `LinkFields` | abstract `models.Model` | `link_title`, `link_page` (FK Page, CASCADE), `link_url`, `open_in_new_tab`, shared `link_panels`. |
| `Menu` | `@register_snippet`, `index.Indexed`, `ClusterableModel` | `title`, unique `slug` (used by `{% menu "slug" %}`); inline `menu_items`. Ordered by title. |
| `MenuItem` | `LinkFields`, `ClusterableModel`, `Orderable` | `ParentalKey` → `Menu` (`menu_items`); inline `sub_items`. |
| `SubMenuItem` | `LinkFields`, `Orderable` | `ParentalKey` → `MenuItem` (`sub_items`). |

### Public Functions & Methods (`LinkFields`)
- `clean()` — normalizes `link_title` via `normalize_link_title()` (trim; no visible character → `""`), then: exactly one of `link_page` / `link_url`; external URLs require `link_title`.
- `title` (property) — `link_title` → page title → URL.
- `get_url(request=None)` — page URL (site-relative) or `link_url`; `url` property = `get_url()`.
- `is_visible()` — external links always; page links only if `live and show_in_menus`.

### Internal References
- Dependent files: `navigation/services.py`, `home/management/commands/seed_site.py`, `tests/test_menu_validation.py`, `tests/test_navigation.py`, `tests/test_pages.py`.

### `navigation/services.py` — navigation service (contract: [docs/specs/01-core-module.md](../docs/specs/01-core-module.md))
- `NavLink` (dataclass): `title`, `url`, `open_in_new_tab`, `is_current`, `is_ancestor`, `children`; properties `is_active`, `aria_current` (`"page"` / `"true"` / `None`).
- `_build_link(item, current_page, request) -> NavLink` — active-state rules (site roots depth ≤ 2 only match exactly).
- `get_menu_links(slug, *, current_page=None, request=None) -> list[NavLink]` — public entry point: prefetching query, visibility filter, parent marked ancestor when a child is active; `[]` for unknown slug. Must not import `django.template`.

### `navigation/templatetags/navigation_tags.py` (`{% load navigation_tags %}`)
- `menu(context, slug, template="navigation/menu.html")` — thin adapter over the service; simple tag; takes `page` and `request` from context and renders the template with `menu_slug`, `links`, `request`.

### `navigation/text.py`
- `normalize_link_title(value) -> str` — pure (no Django): strips whitespace; a title with no visible character (whitespace / Unicode `Cf`) becomes `""`. Re-exported by `navigation/models.py`; reused by the assistant guardrail.

## Module: assistant (`assistant/`) — layered, see [ADR 0001](../docs/adr/0001-architecture-and-ai-boundary.md)

### Overview
AI editor assistant ([spec 03](../docs/specs/03-llm-assistant.md)). A Django app without models
(`assistant/apps.py`, in `INSTALLED_APPS`). Layers are enforced by import-linter (`make arch`):
`management → infrastructure → application → domain`.

### `assistant/domain/` (pure Python, no Django / LLM SDK / pydantic)
- `models.py` — frozen dataclasses `PageNode(page_id, title, live, show_in_menus, parent_id)`, `SuggestionRequest(menu_slug, pages, current_page_ids)`, `SuggestedItem(title, page_id, url, children, action)`, `MenuSuggestion(items, reasoning, confidence)`, `SuggestionEvent(kind, data, suggestion)`; `Action = Literal["keep","add","rename"]`, `EventKind`.
- `ports.py` — `MenuSuggesterPort` (Protocol): `stream(request) -> Iterator[SuggestionEvent]`, ending with one `done` event; its suggestion is untrusted.
- `errors.py` — `SuggestionRejected(code, message)` (`ValueError`); codes: `external_url`, `missing_page`, `unknown_page`, `hidden_page`, `duplicate_page`, `empty_title`, `title_too_long`, `too_deep`, `too_many_items`, `reasoning_too_long`, `bad_action`, `action_mismatch`, `bad_confidence`. `LLMError(code, message)` → `LLMUnavailableError` (transient, after retries), `LLMRequestError` (4xx), `LLMContractError` (`refusal`, `truncated`, `invalid_output`, `tool_rounds_exceeded`, `no_result`).
- `guards.py` — `validate_suggestion(suggestion, pages, current_page_ids=frozenset()) -> MenuSuggestion` (normalized copy or raise); limits `MAX_TOP_LEVEL_ITEMS=8`, `MAX_CHILDREN_PER_ITEM=8`, `MAX_TITLE_LENGTH=60`, `MAX_REASONING_LENGTH=1000`; invariant: `add` ⇔ page not in the current menu.

### `assistant/application/suggest_menu.py`
- `stream_menu_suggestion(menu_slug, pages, suggester, current_page_ids) -> Iterator[SuggestionEvent]` — relays events; the `done` event carries the guardrail-validated suggestion.
- `suggest_menu(...) -> MenuSuggestion` — non-streaming variant.

### `assistant/infrastructure/`
- `pages.py` — `load_page_nodes() -> list[PageNode]` (Wagtail tree, depth > 1); `list_menu_pages(parent_id, *, limit) -> list[dict] | None` (live in-menu pages only, with `has_children`).
- `menus.py` — `load_menu_tree(slug) -> list[dict] | None` (visible items, URLs hidden); `current_menu_page_ids(slug) -> frozenset[int]`.
- `fake.py` — `FakeMenuSuggester(response, events=())`: scripted port implementation; records `requests`.
- `llm/settings.py` — `LLMSettings` (prefix `LLM_`): `base_url`, `api_key: SecretStr | None`, `model`, `timeout_seconds`, `max_tokens`, `max_retries`, `max_tool_rounds`; `hide_input_in_errors=True`.
- `llm/client.py` — `ChatClient(settings, *, transport=None, sleep=time.sleep)`: `stream_chat(messages, *, tools, tool_choice, response_format) -> Iterator[str | ChatResult]`; httpx SSE; retries 429/5xx/network with backoff; logs model, latency_ms, tokens. `ChatResult`, `ToolCall`.
- `llm/schemas.py` — Pydantic `MenuSuggestionOut` / `ItemOut` / `ChildOut` (+ `to_domain()`); `strict_json_schema(model)`; `response_format()`.
- `llm/tools.py` — `ToolRegistry(tools, max_output_chars=4000)` with `specs()` / `execute(name, raw_arguments) -> ToolOutcome`; `Tool`, `ToolError`; `default_registry()` = `list_pages` (`ListPagesArgs`) + `get_menu` (`GetMenuArgs`).
- `llm/suggester.py` — `OpenAICompatSuggester(client, tools, *, max_tool_rounds, max_validation_retries=2)`: implements the port (tool loop, refusal / length handling, self-correction).
- `llm/factory.py` — `build_suggester(settings=None)`.

### `assistant/management/commands/suggest_menu.py`
- `manage.py suggest_menu <slug>` (`make suggest-menu MENU=...`): composition root; streams `tool_start` / `tool_result` / `delta` / `retry` / `done` to stdout; `LLMError` / `SuggestionRejected` → `CommandError`.

## Module: core (`core/`)

### Overview
Shared StreamField blocks; no models.

### `core/blocks.py`
| Symbol | Base | Template | Notes |
| :--- | :--- | :--- | :--- |
| `HeadingBlock` | `StructBlock` | `blocks/heading.html` | `text`, `size` (h2/h3/h4). |
| `ParagraphBlock` | `RichTextBlock` | `blocks/paragraph.html` | Limited rich-text features. |
| `ImageWithCaptionBlock` | `StructBlock` | `blocks/image.html` | `image`, `alt_text` (falls back to image title), `caption`. |
| `QuoteBlock` | `StructBlock` | `blocks/quote.html` | `quote`, `attribution`. |
| `CallToActionBlock` | `StructBlock` | `blocks/cta.html` | `text`, `page` or `url`; `clean(value)` raises `StructBlockValidationError` unless exactly one is set. |
| `RawEmbedBlock` | `RawHTMLBlock` | `blocks/embed.html` | Unescaped HTML — trusted editors only. |
| `BaseStreamBlock` | `StreamBlock` | — | `heading`, `paragraph`, `image`, `quote`, `cta`, `embed`. Used by `HomePage.body` and `StandardPage.body`. |

## Templates & Static (`templates/`, `static/`)
| Path | Purpose |
| :--- | :--- |
| `templates/base.html` | Layout, SEO `<title>`/description/canonical, skip link, header + main menu + mobile toggle, footer menu, `wagtailuserbar`. |
| `templates/home/home_page.html`, `standard_page.html`, `contact_page.html`, `contact_page_landing.html` | One template per page type (+ form landing). |
| `templates/blocks/*.html` | One template per StreamField block. |
| `templates/navigation/menu.html`, `footer_menu.html` | Menu markup (`aria-current`, `is-active`, `submenu`, `target="_blank" rel="noopener noreferrer"`). |
| `templates/404.html`, `500.html` | Error pages. |
| `static/js/nav.js` | Dependency-free mobile toggle, dropdown toggles, Escape-to-close. |
| `static/css/site.css` | Site stylesheet. |

## Tests (`tests/`)

- `tests/assistant/` — guardrail negative tests (`test_guards.py`), secret-masking tests (`test_llm_settings.py`), Wagtail adapter tests (`test_pages_adapter.py`).
- `tests/assistant/llm/` — offline LLM tests over `ScriptedTransport` (`fakes.py`): transport (`test_client.py`), adapter loop (`test_suggester.py`), real tools (`test_tools.py`), command (`test_command.py`).
| File | Covers |
| :--- | :--- |
| `tests/conftest.py` | Fixtures `root_page`, `seeded` (runs `seed_site`, returns `{slug: specific page}`). |
| `tests/test_pages.py` | Parent/child rules, `max_count`, HomePage CTA validation, seeding (idempotent / `--force`), page rendering, SEO fields, StreamField blocks. |
| `tests/test_menu_validation.py` | `LinkFields.clean`, title/URL fallbacks, `CallToActionBlock.clean`. |
| `tests/test_navigation.py` | Menu rendering, dropdown, footer, landmarks, active state, visibility (`show_in_menus`, unpublished), missing menu, admin edit view with nested inline. |
| `tests/test_contact_form.py` | Form render, valid submission (stored + emailed), invalid submission. |
| `tests/contracts/test_navigation_service.py` | Navigation service contract: `NavLink` DTO, positive cases, edge cases (unknown slug, empty menu, site root, visibility, one level), invalid links, constant query count, tag-as-adapter. |
| `tests/contracts/test_navigation_properties.py` | Hypothesis property tests (200 examples each): link validation iff-property; service vs. reference model for visibility/order/nesting/determinism. |
| `tests/contracts/test_navigation_regressions.py` | Pinned Hypothesis counterexamples: invisible link titles (space, NBSP, zero-width, BOM). |

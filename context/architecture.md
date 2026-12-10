# System Architecture

## High-Level Overview

A conventional **Django + Wagtail monolith** (server-rendered HTML). Wagtail owns the page tree,
admin UI, revisions, images, documents, search (database backend) and form submissions. Project
code is split into three small Django apps plus a settings package:

- `config/` — settings (`base` / `dev` / `prod`), URL routing, WSGI/ASGI.
- `home/` — page models (`HomePage`, `StandardPage`, `ContactPage`) and the `seed_site` command.
- `navigation/` — menu data model (`Menu` snippet → `MenuItem` → `SubMenuItem`).
- `core/` — cross-cutting presentation pieces: StreamField blocks and the `{% menu %}` template tag.
- `assistant/` — AI editor assistant in three layers (domain / application / infrastructure)
  behind the `MenuSuggesterPort`; see [ADR 0001](../docs/adr/0001-architecture-and-ai-boundary.md)
  and the [threat model](../docs/security/threat-model.md).

```mermaid
graph TD
    Browser["Browser"] --> URLs["config/urls.py"]
    URLs -->|"/admin/"| Admin["Wagtail admin<br/>(pages, snippets, images, forms)"]
    URLs -->|"/django-admin/"| DjAdmin["Django admin"]
    URLs -->|"/documents/"| Docs["Wagtail documents"]
    URLs -->|"catch-all ''"| Serve["Wagtail page serving"]
    Serve --> Pages["home/models.py<br/>HomePage · StandardPage · ContactPage"]
    Pages --> Blocks["core/blocks.py<br/>BaseStreamBlock"]
    Pages --> Tpl["templates/home/*.html<br/>extends base.html"]
    Tpl --> Tag["navigation/templatetags/navigation_tags.py<br/>{% menu slug %}"]
    Tag --> Svc["navigation/services.py<br/>get_menu_links · NavLink"]
    Svc --> Nav["navigation/models.py<br/>Menu · MenuItem · SubMenuItem"]
    Blocks --> BlockTpl["templates/blocks/*.html"]
    Pages -->|ContactPage.serve POST| Mail["Email backend (EMAIL_URL)"]
    Pages --> DB[("PostgreSQL 17")]
    Nav --> DB
    Admin --> DB
    Seed["manage.py seed_site"] --> Pages
    Seed --> Nav
```

## Subsystems & Layers

### 1. Presentation Layer
- **Location**: `templates/`, `static/`, `navigation/templatetags/navigation_tags.py`, block `Meta.template`s.
- **Responsibilities**: `templates/base.html` renders `<title>`/meta description from
  `seo_title`/`search_description`, the header with `{% menu "main" %}` and a mobile toggle,
  and the footer with `{% menu "footer" template="navigation/footer_menu.html" %}`.
  `static/js/nav.js` handles the hamburger toggle, dropdown toggles (`aria-expanded`) and
  Escape-to-close. `static/css/site.css` is the only stylesheet.

### 2. Domain / Content Model Layer
- **Location**: `home/models.py`, `navigation/models.py`, `core/blocks.py`.
- **Responsibilities**: page-type tree rules (`parent_page_types`, `subpage_types`, `max_count`),
  admin panels, search fields, and validation invariants (page-or-URL exactly-one rules in
  `HomePage.clean`, `LinkFields.clean`, `CallToActionBlock.clean`).

### 3. Data / Infrastructure Layer
- **Location**: `config/settings/*.py`, `docker-compose.yml`, `Dockerfile`, migrations.
- **Responsibilities**: PostgreSQL via `DATABASE_URL` (`CONN_MAX_AGE=60`, health checks),
  email via `EMAIL_URL` (console by default), file storage for media, WhiteNoise compressed
  manifest storage in prod, HTTPS/HSTS/secure-cookie hardening in `prod.py`.

### 4. AI Assistant (`assistant/`, layered)
- **Domain** (`assistant/domain/`): DTOs, `MenuSuggesterPort`, `SuggestionRejected`, guardrail
  `validate_suggestion`. Pure Python; reuses `navigation/text.py`.
- **Application** (`assistant/application/`): `stream_menu_suggestion` / `suggest_menu` = port
  stream + guardrail on the final result, always.
- **Infrastructure** (`assistant/infrastructure/`): page-tree and menu loaders, fake suggester,
  `llm/` = `ChatClient` (httpx SSE, OpenAI-compatible), Pydantic output schema, `ToolRegistry`
  with `list_pages` / `get_menu`, `OpenAICompatSuggester` (the port adapter).
- **Management** (`assistant/management/commands/suggest_menu.py`): composition root, streams
  events to the terminal.
- **Boundaries** (import-linter, `make arch`): domain imports no `django`/`wagtail`/`pydantic`/
  LLM SDKs; `management → infrastructure → application → domain`; site apps never import
  `assistant` (it is enabled only by name in `INSTALLED_APPS`).

```mermaid
graph LR
    Cmd["assistant.management<br/>suggest_menu command"] --> Infra
    Cmd --> App
    Infra["assistant.infrastructure<br/>pages · menus · fake · llm.*"] --> App["assistant.application<br/>stream_menu_suggestion"]
    App --> Dom["assistant.domain<br/>ports · models · guards"]
    Infra --> Dom
    Dom --> Text["navigation/text.py<br/>(pure)"]
    Infra --> Wagtail[("Wagtail Page tree / Menu")]
    Infra -->|"HTTPS SSE /chat/completions"| LLM["OpenAI-compatible LLM<br/>(OpenAI / Ollama)"]
```

Request flow of `suggest_menu main`: load page snapshot + current menu IDs → model call with JSON
Schema and tools → tool rounds (allowlist, validated args, truncated output) → JSON parsed by
Pydantic → domain guardrail (self-correction retries on failure) → `done` → guardrail again in the
application layer → printed. See [spec 03](../docs/specs/03-llm-assistant.md).

## Data Flow & Lifecycle

### Page request (`GET /about/`)
1. `config/urls.py` routes everything not matched by `admin/`, `django-admin/`, `documents/`
   (and static/media in DEBUG) to `wagtail.urls`.
2. Wagtail resolves the path against the `Site` root (the `HomePage`) and calls
   `page.serve()`, which renders `templates/home/<model>_page.html` with `page` in context.
3. The template renders `page.body` (StreamField); each block renders via its
   `templates/blocks/*.html`.
4. `base.html` calls `{% menu "main" %}` → `menu()` → `navigation.services.get_menu_links(slug, current_page, request)`:
   loads the `Menu` with `prefetch_related` on items/sub-items/pages, filters out items whose
   page is not `live` or not `show_in_menus` (`LinkFields.is_visible`), builds `NavLink`
   dataclasses and computes active state.
5. Active state (`_build_link`): exact page → `is_current` (`aria-current="page"`); page path is
   a prefix of the current page's path and depth > 2 → `is_ancestor` (`aria-current="true"`);
   a parent whose child is active is also marked ancestor. Site roots (depth ≤ 2) only match
   exactly, so "Home" is not active everywhere.

### Contact form (`POST /contact/`)
1. `ContactPage` (`AbstractEmailForm`) builds a form from its `FormField` rows.
2. Valid → `FormSubmission` stored, email sent to `to_address` with `subject`, landing template
   `contact_page_landing.html` shows `thank_you_text`.
3. Invalid → page re-rendered with errors (`role="alert"`), nothing stored or sent.

### Seeding (`make seed` / `seed_site [--force]`)
Runs in one transaction: aborts if a `HomePage` exists (unless `--force`, which re-points
`Site` roots and deletes the old tree and all menus), deletes Wagtail's default welcome page,
creates and publishes Home → About, Services (→ Web Design, Consulting), Contact (with
Name/Email/Message fields), points the default `Site` at Home, and creates the `main` (with
Services dropdown) and `footer` menus.

### Deployment
`Dockerfile` builds a uv venv in `/opt/venv` and defaults to gunicorn with
`config.settings.prod`. `docker-compose.yml` overrides the command for dev
(`migrate` + `runserver`, source bind-mounted) and runs `postgres:17` with a healthcheck.
TLS is expected to terminate at a reverse proxy that sets `X-Forwarded-Proto`.

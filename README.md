# Wagtail Home

A small, production-ready-ish [Wagtail 7.4 LTS](https://docs.wagtail.org/en/stable/releases/7.4.html) site on
Django 5.2 LTS and PostgreSQL 17, with admin-editable menus (including dropdowns), a contact form
and shared StreamField blocks.

- **Python** 3.12 (pinned in `.python-version`)
- **Dependencies & virtualenv:** [uv](https://docs.astral.sh/uv/) only — `pyproject.toml` + `uv.lock`
- **Database:** PostgreSQL 17 via psycopg 3
- **Config:** environment variables (`django-environ`), see `.env.example`

## Course project

**Track 4 — own project:** extract one isolated module, refactor it and cover it with contracts.

### User pain

Small organisations (a studio, a workshop, a consultancy) run their site without an in-house
developer. Editors must be able to change site navigation themselves, safely: no broken links,
no hidden or unpublished pages leaking into menus, no menus nested so deep they break on mobile.
Today the menu logic is split between `navigation/` (models) and a template tag in `core/`
(rendering and active state), so it can only be used from templates and its rules are implicit.

### Isolated module: navigation service

The navigation module becomes a self-contained service with an explicit contract:

- `navigation/services.py` — a pure entry point, `get_menu_links(slug, current_page, request)`,
  returning typed `NavLink` DTOs. It owns all menu rules: exactly one link target (page **or**
  URL), one nesting level, visibility (`live` and `show_in_menus`), active / ancestor state.
- `{% menu %}` becomes a thin adapter over the service; templates no longer contain logic.
- Contract tests in `tests/contracts/` pin the public behaviour: DTO shape, validation errors,
  visibility, active-state rules, unknown slug returns `[]`, and a fixed query count (no N+1).

The same service will later be reused by an API and an MCP server, which is why it must not
depend on templates.

### Roadmap (5 weeks)

| Week | Focus | Deliverable |
| :--- | :--- | :--- |
| **W1** | Skeleton | Wagtail + Postgres, page types, menus, Docker, `make ci`, agent context (`AGENTS.md`, `context/`) |
| **W2** | Core module + tests | Navigation extracted into `navigation/services.py`, template tag as adapter, contract tests |
| **W2+** | Test hardening | Seams audit, "returned nothing" litmus test, Hypothesis property tests, pinned counterexamples, manual mutation gate |
| **W2++** | Architecture & security | ADR + AI port (`assistant/`), import-linter boundaries, threat model (OWASP LLM Top 10), SAST + gitleaks + pip-audit, output guardrail with negative tests, CI workflow |
| **W3** | LLM | Editor assistant in the admin: suggests menu structure and link titles from the page tree, validated by the service contract |
| **W4** | RAG + MCP | RAG over published page content for an on-site Q&A widget; MCP server exposing pages and menus (read, draft changes) via the navigation service |
| **W5** | Evals | Labelled dataset for Q&A answers and menu suggestions, automated eval run in CI, quality report |

**Status:** W1, W2, test hardening, the architecture & security baseline and the W3 LLM menu
assistant (CLI) done. Specs: [01 core module](docs/specs/01-core-module.md),
[02 test hardening](docs/specs/02-test-hardening.md), [03 LLM assistant](docs/specs/03-llm-assistant.md).
Decisions: [ADR 0001](docs/adr/0001-architecture-and-ai-boundary.md). Security:
[threat model](docs/security/threat-model.md).

## Quick start

Requirements: `uv` and Docker (for PostgreSQL).

```bash
make setup && make superuser && make run
```

Open http://localhost:8000 (site) and http://localhost:8000/admin/ (Wagtail admin).

`make setup` creates `.env` from `.env.example`, installs dependencies (`uv sync`), starts the
Postgres container, applies migrations and seeds the demo site.

> Ports 5432 or 8000 already taken? Change `POSTGRES_PORT` (and the port in `DATABASE_URL`) and
> `WEB_PORT` in `.env`; for the local dev server use `make run PORT=8010`.

## Everything via `make`

The `Makefile` is the single entry point; every Python command runs through `uv run`.
Run `make` (or `make help`) to list all targets.

| Area | Targets |
|---|---|
| Setup | `help`, `install`, `env`, `setup` |
| Run | `run` (`PORT=`), `shell`, `superuser`, `suggest-menu` (`MENU=main`) |
| Database | `migrations`, `migrate`, `seed` (`ARGS=--force`), `db-up`, `db-down`, `db-shell`, `db-reset` (`FORCE=1`), `dump`, `restore FILE=...` |
| Quality | `lint` (incl. bandit SAST rules), `format`, `test` (`ARGS=`), `cov`, `check`, `arch` (import-linter), `security` (gitleaks + pip-audit), `ci` |
| Static & Wagtail | `collectstatic`, `update-index`, `fixtree` |
| Docker | `up`, `down`, `build`, `logs` (`SERVICE=`), `dc-shell`, `dc-migrate`, `dc-seed`, `dc-superuser`, `dc-test` |
| Maintenance | `lock`, `upgrade`, `clean` |

Common variables: `SETTINGS` (default `config.settings.dev`), `UV`, `DC`.

`make ci` is the single verification command (also run by GitHub Actions on every PR):
lint + SAST, architecture contracts, tests, Django checks, secret scan and dependency audit.
It needs Postgres (`make db-up`) and Docker (for gitleaks); no LLM API key is required.

Examples:

```bash
make test ARGS="-k navigation -x"
make dump                                  # -> backups/db-YYYYmmdd-HHMMSS.dump
make restore FILE=backups/db-20260101-120000.dump
make db-reset FORCE=1                      # no confirmation prompt
make run SETTINGS=config.settings.prod     # any target with other settings
```

## Without make

```bash
cp .env.example .env
uv sync
docker compose up -d --wait db
uv run python manage.py migrate
uv run python manage.py seed_site
uv run python manage.py createsuperuser
uv run python manage.py runserver
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

## Docker

```bash
docker compose up --build        # or: make build && make up
```

- `db`: `postgres:17` with a healthcheck and a named volume.
- `web`: built from `Dockerfile` (uv binary copied from `ghcr.io/astral-sh/uv`, `uv sync --frozen`,
  venv in `/opt/venv`). Compose runs it with dev settings: `migrate` then `runserver` on port 8000,
  with the source bind-mounted for live reload.
- The image's default `CMD` is gunicorn with `config.settings.prod` (for real deployments).

Seed the demo content and create an admin inside the container:

```bash
make dc-seed && make dc-superuser
```

## Project layout

```
config/            settings (base/dev/prod), urls, wsgi/asgi
assistant/         AI editor assistant: domain (port, DTOs, guardrail) / application / infrastructure
core/              shared StreamField blocks
home/              HomePage, StandardPage, ContactPage, seed_site command
navigation/        Menu snippet, MenuItem, SubMenuItem, navigation service, {% menu %} tag
templates/         base.html, page templates, block templates, menu templates
static/            css/site.css, js/nav.js
tests/             pytest-django test suite (contracts/: contract, property and regression tests)
docs/              specs/, adr/ (architecture decisions), security/threat-model.md
```

## Pages

| Page | Parent | Notes |
|---|---|---|
| `HomePage` | root | `max_count = 1`; hero (title, subtitle, image, CTA page or URL) + body |
| `StandardPage` | HomePage, StandardPage | intro + body (About, Services, ...) |
| `ContactPage` | HomePage | `AbstractEmailForm`, `max_count = 1`; form fields, landing text, email settings |

Body blocks (`core/blocks.py`): heading, rich text paragraph, image with caption, quote,
call-to-action (page **or** external URL), raw HTML embed.

SEO: `seo_title` and `search_description` from the Promote tab are rendered in `<title>` and
`<meta name="description">`.

## Menus

Menus are snippets (**Snippets → Menus** in the admin), identified by `slug`:

```
Menu (title, slug)
 └── MenuItem      link_title, link_page | link_url, open_in_new_tab
      └── SubMenuItem   same fields — one dropdown level
```

- Exactly one of *page* / *external URL* is required; external links also need a title.
  An empty title falls back to the page title.
- Items linking to unpublished pages or pages with **Show in menus** unchecked are hidden.
- Nesting uses a nested inline (`SubMenuItem` inside `MenuItem`) instead of a self-referencing
  `parent` FK: editors manage dropdown children right inside the parent item, and the schema
  makes deeper nesting or cycles impossible.

Render in templates:

```django
{% load navigation_tags %}
{% menu "main" %}
{% menu "footer" template="navigation/footer_menu.html" %}
```

Active state: the current page gets `aria-current="page"`; a menu item whose page is an ancestor
of the current page (or whose dropdown contains it) gets `aria-current="true"` and `is-active`.
The site root (Home) is only active on an exact match.

## Configuration

All settings come from environment variables (or `.env`, which is git-ignored). See
`.env.example` for the full list. Required in production:

- `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`
- `DATABASE_URL`, `EMAIL_URL`, `WAGTAILADMIN_BASE_URL`

Optional `LLM_*` variables configure the editor assistant (see below). `LLM_API_KEY` is loaded
as a secret and never appears in errors or logs.

## AI menu assistant

`make suggest-menu MENU=main` asks an LLM to propose a structure and titles for a menu. The model
looks at the site through two read-only tools (`list_pages`, `get_menu`) and answers with JSON that
matches a strict schema. The answer is validated against the real page tree: only live in-menu
pages, no URLs, one dropdown level, and actions consistent with the current menu. Tool calls and
the answer stream to the terminal. The command only prints a suggestion; it never edits the menu.
Details: [spec 03](docs/specs/03-llm-assistant.md).

Any OpenAI-compatible endpoint works. Set it in `.env`:

```bash
# OpenAI
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
LLM_API_KEY=sk-...                 # your key; .env is git-ignored

# or local Ollama (no key): ollama serve && ollama pull qwen2.5:7b
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=qwen2.5:7b
```

Limits: `LLM_TIMEOUT_SECONDS`, `LLM_MAX_TOKENS`, `LLM_MAX_RETRIES`, `LLM_MAX_TOOL_ROUNDS`.

**Tests need no key and no network:** `make test` (or `make ci`) runs the whole LLM path against
`httpx.MockTransport`, which replays OpenAI-style streaming responses (`tests/assistant/llm/`).

Production settings (`config.settings.prod`) enable HTTPS redirect, HSTS, secure cookies and
WhiteNoise compressed/manifest static files. TLS is expected to terminate at a reverse proxy that
sets `X-Forwarded-Proto`. `make check` runs `check --deploy` against them with dummy secrets.

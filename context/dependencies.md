# Dependencies & Ecosystem

## Internal Dependency Graph

```mermaid
graph LR
    seed["home/management/commands/seed_site.py"] --> homeM["home/models.py"]
    seed --> navM["navigation/models.py"]
    homeM --> blocks["core/blocks.py"]
    tag["navigation/templatetags/navigation_tags.py"] --> svc["navigation/services.py"]
    svc --> navM
    navM --> text["navigation/text.py"]
    guards["assistant/domain/guards.py"] --> text
    usecase["assistant/application/suggest_menu.py"] --> guards
    usecase --> ports["assistant/domain/ports.py"]
    pagesA["assistant/infrastructure/pages.py"] --> amodels["assistant/domain/models.py"]
    dev["config/settings/dev.py"] --> base["config/settings/base.py"]
    prod["config/settings/prod.py"] --> base
```

- **Root Entrypoints**:
  - `manage.py`, `config/wsgi.py`, `config/asgi.py` (Django bootstraps)
  - `home/management/commands/seed_site.py` (out-degree 2)
  - `navigation/templatetags/navigation_tags.py` (loaded by templates; out-degree 1)
  - `config/settings/dev.py`, `config/settings/prod.py` (out-degree 1 each)
- **Core Hub Modules** (most imported internally):
  - `navigation/models.py` (imported by 5 files)
  - `home/models.py` (2)
  - `core/blocks.py` (2)
  - `config/settings/base.py` (2)
- Templates reference code indirectly: block `Meta.template` → `templates/blocks/*`,
  page models → `templates/home/<model_snake>.html`, `{% menu %}` → `templates/navigation/*`.

## Third-Party Libraries

Runtime (`[project.dependencies]` in `pyproject.toml`, locked in `uv.lock`):

| Package | Version | Purpose | Key Usage Files |
| :--- | :--- | :--- | :--- |
| `wagtail` | `>=7.4,<7.5` (LTS) | CMS: pages, admin, snippets, forms, images, docs, search | `home/models.py`, `navigation/models.py`, `core/blocks.py`, `config/urls.py` |
| `django` | `>=5.2,<5.3` (LTS) | Web framework | everywhere |
| `django-modelcluster` | via Wagtail | `ParentalKey`, `ClusterableModel` for nested inlines | `navigation/models.py`, `home/models.py` |
| `django-taggit`, `django-filter` | via Wagtail | Installed apps required by Wagtail | `config/settings/base.py` |
| `django-environ` | `>=0.12` | Env-var config (`env.db`, `env.email`) | `config/settings/base.py` |
| `psycopg[binary]` | `>=3.2` | PostgreSQL driver | `DATABASE_URL` |
| `whitenoise` | `>=6.8` | Static files in prod | `config/settings/prod.py` |
| `gunicorn` | `>=23` | WSGI server in Docker image | `Dockerfile` |
| `pydantic` | `>=2.14.4` | Validation (infrastructure only, never in `assistant.domain`) | `assistant/infrastructure/llm/settings.py` |
| `httpx` | `>=0.29.0` | HTTP client for the OpenAI-compatible LLM API (SSE streaming, timeouts, `MockTransport` in tests) | `assistant/infrastructure/llm/client.py` |
| `pydantic-settings` | `>=2.16.4` | `LLMSettings` from `LLM_*` env vars, `SecretStr` key | `assistant/infrastructure/llm/settings.py` |

Dev (`[dependency-groups] dev`):

| Package | Version | Purpose |
| :--- | :--- | :--- |
| `pytest` | `>=9.2.0` | Test runner |
| `pytest-django` | `>=4.14.0` | Django integration (`--reuse-db`) |
| `pytest-cov` | `>=7.1.0` | Coverage (`make cov`) |
| `hypothesis` | `>=6.170.27` | Property-based tests (`tests/contracts/test_navigation_properties.py`) |
| `ruff` | `>=0.17.6` | Lint + format + bandit `S` rules (SAST) |
| `import-linter` | `>=2.17` | Architecture contracts (`make arch`, `[tool.importlinter]`) |

Tools run without being dependencies (`make security`): `gitleaks` v8.30.1 (Docker image
`zricethezav/gitleaks`, scans git history) and `pip-audit` 2.10.1 (`uv tool run`, audits `uv.lock`).

## External Services & Network Dependencies
- **PostgreSQL 17** — `postgres:17` container (`docker-compose.yml`), connected via `DATABASE_URL`. Required for tests.
- **SMTP / email** — `EMAIL_URL` (default `consolemail://`, prints to stdout). Used by `ContactPage`.
- **Reverse proxy (prod)** — terminates TLS, must send `X-Forwarded-Proto`.
- **Docker images** — `python:3.12-slim-bookworm`, `ghcr.io/astral-sh/uv:0.8`.
- **Tooling** — `uv` (deps/venv), Docker Compose, GNU/BSD `make`.
- **LLM provider** — OpenAI-compatible `/chat/completions` at `LLM_BASE_URL` (OpenAI `gpt-4o-mini` or local Ollama); key in `LLM_API_KEY`. Used only by `suggest_menu`; never contacted by tests.
- **CI** — GitHub Actions `.github/workflows/ci.yml`: Postgres 17 service + `make ci`.

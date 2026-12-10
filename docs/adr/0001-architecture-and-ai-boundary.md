# ADR 0001: Architecture layers and the AI boundary

**Status:** Accepted (2026-12-09)

## Context

The site is a Django 5.2 / Wagtail 7.4 project with three apps: `home` (page types), `core`
(StreamField blocks) and `navigation` (menu models plus the pure `navigation/services.py`
contract from spec 01). Weeks 3–4 add AI features: an LLM editor assistant that proposes menu
structure (W3), RAG over page content and an MCP server (W4). These bring external SDKs
(OpenAI-compatible clients, Ollama, httpx), network calls, secrets and untrusted model output.
Without a boundary, SDK types and HTTP concerns would leak into Wagtail models, views and tests,
and every test would need a key or a network mock.

## Decision

1. AI code lives in a separate package, `assistant/`, with three layers:
   - `assistant.domain`: DTOs (`PageNode`, `SuggestionRequest`, `MenuSuggestion`), the port
     `MenuSuggesterPort` (a `typing.Protocol`), domain errors and the output guardrail
     (`guards.validate_suggestion`). Pure Python; may reuse pure helpers such as `navigation.text`.
   - `assistant.application`: use cases (`suggest_menu`) that call the port and always pass its
     output through the guardrail.
   - `assistant.infrastructure`: adapters, i.e. the Wagtail page-tree loader, `FakeMenuSuggester`
     for tests, LLM configuration (`LLMSettings`) and, in W3, the real LLM client.
2. The port is the only way to reach a model. The domain never imports `openai`, `anthropic`,
   `httpx`, `ollama`, `django`, `wagtail` or `pydantic`.
3. Dependencies point inward only: `infrastructure → application → domain`. Site apps
   (`navigation`, `home`, `core`, `config`) never import `assistant`; the assistant consumes them.
4. The rules are enforced by import-linter contracts in `pyproject.toml` (`make arch`, part of
   `make ci`).

## Consequences

- Positive: providers (Ollama / cloud) can be swapped without touching the domain. Use cases and
  guardrails are tested with a fake adapter: fast, offline, no API key in CI.
- Positive: model output is untrusted by construction; the guardrail sits between port and caller.
- Trade-off: DTOs must be mapped from Wagtail pages and from SDK responses (extra code).
- Trade-off: the codebase is mixed. Existing apps stay classic Django; only `assistant/` is
  layered. Contributors must know which style applies where.
- Trade-off: pydantic schemas for structured output (W3) belong in infrastructure and are mapped
  to domain dataclasses, so the schema is defined twice.

## Rejected Alternatives

- **Call the LLM SDK directly from views, template tags or Wagtail hooks.** Fastest to write,
  but it couples the site to a vendor, needs network in tests and leaves output unvalidated.
- **LangChain / LlamaIndex as the abstraction layer.** A large dependency surface and its own
  types leaking into the domain; one OpenAI-compatible client behind our own port is enough.
- **Re-layer every app (hexagonal Wagtail).** Wagtail models are the domain by design; wrapping
  them in repositories adds code without benefit. Layers apply only where external I/O is.

# Spec 03: LLM menu assistant (structured output, tool calling, streaming)

**Status:** implemented (HW5, week 3). Builds on [ADR 0001](../adr/0001-architecture-and-ai-boundary.md)
and the [threat model](../security/threat-model.md).

## Scenario

An editor runs `make suggest-menu MENU=main` (`manage.py suggest_menu main`). The model browses the
page tree and the current menu through two read-only tools, then returns a structured suggestion.
Tool calls, the streamed answer and the validated result are printed live. Nothing is written to
the menu: publishing stays a human action in the Wagtail admin (LLM06).

## Flow

```
suggest_menu command (assistant/management)
  └─ stream_menu_suggestion (application)  ── guardrail on the final result
       └─ OpenAICompatSuggester.stream (infrastructure, implements MenuSuggesterPort)
            ├─ ChatClient.stream_chat  ── httpx, SSE, timeouts, retries, max_tokens, metrics log
            ├─ ToolRegistry.execute    ── allowlist, Pydantic args, truncation
            └─ MenuSuggestionOut       ── Pydantic schema -> JSON Schema -> response_format
```

## Contract

| Part | Rule | Where |
| :--- | :--- | :--- |
| Config | `LLM_BASE_URL`, `LLM_API_KEY` (`SecretStr`), `LLM_MODEL`, `LLM_TIMEOUT_SECONDS`, `LLM_MAX_TOKENS`, `LLM_MAX_RETRIES`, `LLM_MAX_TOOL_ROUNDS` | `infrastructure/llm/settings.py` |
| Transport | connect 5 s / read `LLM_TIMEOUT_SECONDS`; retry 429, 5xx, network, timeouts with backoff 0.5 s, 1 s, ... (max 8 s, honours `Retry-After`); 4xx fail at once; `max_tokens` always sent | `infrastructure/llm/client.py` |
| Metrics | one log line per call: `model`, `latency_ms`, `input_tokens`, `output_tokens`, `finish_reason`; never the key or the prompt | `assistant.llm` logger |
| Output schema | `items[]` (`page_id`, `title` ≤ 60, `action` ∈ keep/add/rename, `children[]` without children), `confidence` 0..1, `reasoning` ≤ 1000 | `infrastructure/llm/schemas.py` |
| Constrained decoding | `response_format={"type": "json_schema", "strict": true}`; length/range keywords are stripped from the sent copy (OpenAI strict subset) and enforced by Pydantic | `strict_json_schema()` |
| Business invariants | page exists, is live and `show_in_menus`; no URL; no duplicates; `add` only for pages not in the menu, `keep`/`rename` only for pages in it | `domain/guards.py` |
| Edge cases | `refusal` → `LLMContractError("refusal")`; `finish_reason == "length"` → `LLMContractError("truncated")` (no retry) | `infrastructure/llm/suggester.py` |
| Self-correction | invalid JSON / schema error / invariant violation → error text sent back, at most 2 retries, then `LLMContractError("invalid_output")` | same |
| Tools | `list_pages(parent_id?)`, `get_menu(slug)`; read-only; only live in-menu pages; external URLs hidden | `infrastructure/llm/tools.py` |
| Tool guardrails | allowlist (unknown → `{"error": "unknown_tool"}` as role `tool`); `extra="forbid"` args, slug `^[a-z0-9][a-z0-9-]{0,49}$`, `parent_id` 1..2³¹-1; ≤ `LLM_MAX_TOOL_ROUNDS` rounds, then `tool_choice="none"`; output ≤ 4000 chars | same |
| Streaming | events `tool_start` → `tool_result` → `delta`* → (`retry` → `delta`*)* → `done` | `domain/models.SuggestionEvent` |

Upper bound of model calls per request: `LLM_MAX_TOOL_ROUNDS + 1 + 2` (retries), each capped by
`max_tokens` and the timeouts.

## Tests (offline, `make ci`, no key)

`httpx.MockTransport` replays OpenAI-style SSE streams (`tests/assistant/llm/fakes.py`).

- `test_client.py`: streaming deltas, tool-call chunk assembly, retries (429/500/503/connect/read
  timeout), bounded backoff, `Retry-After`, 4xx fail fast, no key or prompt in logs.
- `test_suggester.py`: structured output, schema sent, validation retry for invalid JSON / enum /
  range / draft page / action mismatch, bounded retries, refusal, truncation, valid tool call,
  unknown tool blocked, invalid arguments rejected before execution, `max_tool_rounds`, output
  truncation, crashing tool, event order.
- `test_tools.py`: real tools on the seeded DB, hidden pages never listed, injection in arguments.
- `test_command.py`: the management command end to end with a scripted model.

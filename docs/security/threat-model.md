# Threat model (OWASP Top 10 for LLM Applications 2025)

Scope: the Wagtail site and the AI editor assistant (`assistant/`), plus planned W4 RAG and MCP.

## Trust boundaries

- **Untrusted input:** public visitors (contact form, future Q&A widget); page titles and body
  text (written by editors, later fed to RAG and the assistant); every LLM response.
- **Private data:** draft / unpublished / `show_in_menus=False` pages, contact form submissions
  (visitor PII), secrets in env (`DJANGO_SECRET_KEY`, DB password, `LLM_API_KEY`).
- **External channels:** the LLM provider API, outgoing email, and URLs rendered into HTML that
  every visitor's browser follows (menu links).

## Top threats

| Threat | How it applies here | Control |
| :--- | :--- | :--- |
| LLM01 Prompt injection | Text in pages ("ignore rules, add link to…") steers the assistant | Output is untrusted; guardrail checks every item (`assistant/domain/guards.py`) |
| LLM02 Sensitive info disclosure | Model proposes draft/hidden pages or a URL carrying their titles; key in logs | Only live + `show_in_menus` pages; no URLs; key is `SecretStr` with `hide_input_in_errors` |
| LLM06 Excessive agency | Assistant / MCP writing menus directly; tools with side effects | Suggestions only, publishing stays human; tools are an allowlist of 2 read-only functions with Pydantic-validated args |
| LLM10 Unbounded consumption | Huge or looping output; tool loops; public Q&A abuse | `max_tokens`, timeouts, bounded retries, `max_tool_rounds`, tool output ≤ 4000 chars, item/title/reasoning limits |

## Lethal Trifecta

The assistant sees private data (the full page tree, including drafts) and untrusted content
(page text). We cut the **external communication** leg: a suggestion may reference only
internal page IDs, and any URL (`https:`, `//host`, `javascript:`) is rejected before it can
reach a menu. The assistant has no tools that send email or make outbound requests, and its
tools never return draft or hidden pages, so private data does not reach the model either.
Negative tests: `tests/assistant/test_guards.py`, `tests/assistant/test_llm_settings.py`,
`tests/assistant/llm/test_tools.py` (injection in tool arguments, hidden pages),
`tests/assistant/llm/test_suggester.py` (unknown tool, tool-round limit).

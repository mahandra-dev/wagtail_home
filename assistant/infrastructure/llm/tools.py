"""Tool calling with guardrails.

- Allowlist: only tools registered here can run; an unknown name returns a structured error
  to the model (role "tool") instead of raising.
- Every tool has a Pydantic argument model (`extra="forbid"`); invalid arguments are rejected
  before the tool function runs.
- Output is JSON, truncated to `max_output_chars` (LLM10).
- Tools are read-only and expose only live pages with `show_in_menus`, so draft and hidden
  pages never reach the model (LLM02).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from assistant.infrastructure.menus import load_menu_tree
from assistant.infrastructure.pages import list_menu_pages

logger = logging.getLogger("assistant.llm")

MAX_OUTPUT_CHARS = 4000
MAX_PAGES_PER_CALL = 50
TOOL_NAME_ECHO_CHARS = 64


class ToolError(Exception):
    """An expected failure the model may recover from (e.g. "page not found")."""


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    args_model: type[BaseModel]
    func: Callable[[Any], Any]

    def spec(self) -> dict[str, Any]:
        schema = self.args_model.model_json_schema()
        schema.pop("title", None)
        return {
            "type": "function",
            "function": {"name": self.name, "description": self.description, "parameters": schema},
        }


@dataclass(frozen=True)
class ToolOutcome:
    ok: bool
    content: str  # what goes back to the model as the role "tool" message


class ToolRegistry:
    def __init__(self, tools: list[Tool], max_output_chars: int = MAX_OUTPUT_CHARS):
        self._tools = {tool.name: tool for tool in tools}
        self.max_output_chars = max_output_chars

    @property
    def names(self) -> list[str]:
        return sorted(self._tools)

    def specs(self) -> list[dict[str, Any]]:
        return [self._tools[name].spec() for name in self.names]

    def execute(self, name: str, raw_arguments: str) -> ToolOutcome:
        tool = self._tools.get(name)
        if tool is None:
            return self._error(
                "unknown_tool",
                f"Tool '{name[:TOOL_NAME_ECHO_CHARS]}' is not allowed. Allowed: {self.names}.",
            )
        try:
            args = tool.args_model.model_validate_json(raw_arguments or "{}")
        except ValidationError as exc:
            details = [
                {"loc": list(err["loc"]), "msg": err["msg"]}
                for err in exc.errors(include_input=False, include_url=False)
            ]
            return self._error("invalid_arguments", "Arguments rejected.", details=details)
        try:
            result = tool.func(args)
        except ToolError as exc:
            return self._error("tool_error", str(exc))
        except Exception:
            logger.exception("tool %s failed", name)
            return self._error("tool_failed", "The tool failed; do not retry it.")
        return ToolOutcome(ok=True, content=self._truncate(json.dumps(result, ensure_ascii=False)))

    def _error(self, code: str, message: str, **extra: Any) -> ToolOutcome:
        payload = {"error": code, "message": message, **extra}
        return ToolOutcome(
            ok=False, content=self._truncate(json.dumps(payload, ensure_ascii=False))
        )

    def _truncate(self, text: str) -> str:
        if len(text) <= self.max_output_chars:
            return text
        dropped = len(text) - self.max_output_chars
        return f"{text[: self.max_output_chars]}... [truncated {dropped} chars]"


# ----------------------------------------------------------------------------- tools


class ListPagesArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    parent_id: int | None = Field(
        default=None,
        ge=1,
        le=2**31 - 1,
        description="List the children of this page; omit or null for the site root pages.",
    )


class GetMenuArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slug: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,49}$", description='Menu slug, e.g. "main".')


def _list_pages(args: ListPagesArgs) -> dict[str, Any]:
    pages = list_menu_pages(args.parent_id, limit=MAX_PAGES_PER_CALL + 1)
    if pages is None:
        raise ToolError(f"Page {args.parent_id} does not exist or is not visible in menus.")
    return {
        "parent_id": args.parent_id,
        "pages": pages[:MAX_PAGES_PER_CALL],
        "truncated": len(pages) > MAX_PAGES_PER_CALL,
    }


def _get_menu(args: GetMenuArgs) -> dict[str, Any]:
    items = load_menu_tree(args.slug)
    if items is None:
        raise ToolError(f"Menu '{args.slug}' does not exist.")
    return {"slug": args.slug, "items": items}


def default_registry() -> ToolRegistry:
    return ToolRegistry(
        [
            Tool(
                name="list_pages",
                description=(
                    "Read-only. List live pages shown in menus: the site root pages, or the "
                    "children of `parent_id`. Each page has page_id, title, has_children."
                ),
                args_model=ListPagesArgs,
                func=_list_pages,
            ),
            Tool(
                name="get_menu",
                description=(
                    "Read-only. The current items of a menu (page_id, title, children). "
                    "External links appear with page_id null."
                ),
                args_model=GetMenuArgs,
                func=_get_menu,
            ),
        ]
    )

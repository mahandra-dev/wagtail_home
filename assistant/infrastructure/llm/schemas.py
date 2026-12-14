"""Structured-output contract for the menu suggestion (Pydantic v2), mapped to domain DTOs.

The JSON Schema goes to the provider as `response_format` (constrained decoding). OpenAI's strict
mode accepts only a subset of JSON Schema, so `strict_json_schema` drops length / range keywords
from the copy that is sent; Pydantic still enforces all of them on the reply, and the domain
guardrail adds the invariants a schema cannot express (page exists, is live, action vs menu).
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from assistant.domain.guards import (
    MAX_CHILDREN_PER_ITEM,
    MAX_REASONING_LENGTH,
    MAX_TITLE_LENGTH,
    MAX_TOP_LEVEL_ITEMS,
)
from assistant.domain.models import MenuSuggestion, SuggestedItem

SCHEMA_NAME = "menu_suggestion"
_UNSUPPORTED_IN_STRICT = {
    "title",
    "default",
    "minLength",
    "maxLength",
    "minimum",
    "maximum",
    "exclusiveMinimum",
    "exclusiveMaximum",
    "minItems",
    "maxItems",
    "pattern",
}


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ChildOut(_Strict):
    page_id: int = Field(ge=1, description="ID of an existing live page")
    title: str = Field(min_length=1, max_length=MAX_TITLE_LENGTH)
    action: Literal["keep", "add", "rename"]


class ItemOut(_Strict):
    page_id: int = Field(ge=1, description="ID of an existing live page")
    title: str = Field(min_length=1, max_length=MAX_TITLE_LENGTH)
    action: Literal["keep", "add", "rename"]
    children: list[ChildOut] = Field(max_length=MAX_CHILDREN_PER_ITEM)


class MenuSuggestionOut(_Strict):
    items: list[ItemOut] = Field(min_length=1, max_length=MAX_TOP_LEVEL_ITEMS)
    confidence: float = Field(ge=0, le=1, description="0..1, how sure you are")
    reasoning: str = Field(
        min_length=1, max_length=MAX_REASONING_LENGTH, description="Why this structure"
    )

    def to_domain(self) -> MenuSuggestion:
        return MenuSuggestion(
            items=tuple(
                SuggestedItem(
                    title=item.title,
                    page_id=item.page_id,
                    action=item.action,
                    children=tuple(
                        SuggestedItem(title=c.title, page_id=c.page_id, action=c.action)
                        for c in item.children
                    ),
                )
                for item in self.items
            ),
            reasoning=self.reasoning,
            confidence=self.confidence,
        )


def strict_json_schema(model: type[BaseModel]) -> dict[str, Any]:
    """The model's JSON Schema in the subset accepted by OpenAI strict mode (and Ollama)."""

    def clean(node: Any) -> Any:
        if isinstance(node, dict):
            out = {}
            for key, value in node.items():
                if key in ("properties", "$defs"):  # maps of name -> schema: keep the names
                    out[key] = {name: clean(schema) for name, schema in value.items()}
                elif key not in _UNSUPPORTED_IN_STRICT:
                    out[key] = clean(value)
            if out.get("type") == "object" and "properties" in out:
                out["additionalProperties"] = False
                out["required"] = list(out["properties"])
            return out
        if isinstance(node, list):
            return [clean(v) for v in node]
        return node

    return clean(model.model_json_schema())


def response_format() -> dict[str, Any]:
    return {
        "type": "json_schema",
        "json_schema": {
            "name": SCHEMA_NAME,
            "strict": True,
            "schema": strict_json_schema(MenuSuggestionOut),
        },
    }

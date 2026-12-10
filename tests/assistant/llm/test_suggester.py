"""Adapter tests: structured output, self-correction loop, tool calling and streaming events.

Offline: the model is `ScriptedTransport`, the tools are fakes (no database).
"""

import json

import pytest
from pydantic import BaseModel, ConfigDict

from assistant.application.suggest_menu import stream_menu_suggestion, suggest_menu
from assistant.domain.errors import LLMContractError
from assistant.domain.models import PageNode
from assistant.infrastructure.llm.client import ChatClient
from assistant.infrastructure.llm.suggester import OpenAICompatSuggester
from assistant.infrastructure.llm.tools import Tool, ToolRegistry
from tests.assistant.llm.fakes import ScriptedTransport, reply, settings

PAGES = (
    PageNode(page_id=1, title="Home", live=True, show_in_menus=True),
    PageNode(page_id=2, title="About", live=True, show_in_menus=True, parent_id=1),
    PageNode(page_id=3, title="Services", live=True, show_in_menus=True, parent_id=1),
    PageNode(page_id=4, title="Draft", live=False, show_in_menus=True, parent_id=1),
)
CURRENT = frozenset({1, 2})  # Home and About are already in the menu


def answer(*items, confidence=0.8, reasoning="Sections first."):
    return json.dumps({"items": list(items), "confidence": confidence, "reasoning": reasoning})


def item(page_id, title, action, children=()):
    return {"page_id": page_id, "title": title, "action": action, "children": list(children)}


VALID = answer(
    item(1, "Home", "keep"),
    item(2, "About us", "rename"),
    item(3, "Services", "add"),
)


class SlugArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slug: str


class Recorder:
    def __init__(self, result=None):
        self.calls = []
        self.result = result if result is not None else {"items": []}

    def __call__(self, args):
        self.calls.append(args)
        return self.result


def build(*script, tools=None, max_tool_rounds=3, max_output_chars=4000):
    transport = ScriptedTransport(*script)
    client = ChatClient(settings(), transport=transport, sleep=lambda _: None)
    tool = Recorder()
    registry = tools or ToolRegistry(
        [Tool("get_menu", "Current menu", SlugArgs, tool)], max_output_chars=max_output_chars
    )
    suggester = OpenAICompatSuggester(client, registry, max_tool_rounds=max_tool_rounds)
    return suggester, transport, tool


def run(suggester):
    return list(stream_menu_suggestion("main", PAGES, suggester, CURRENT))


def kinds(events):
    """Event kinds with consecutive deltas collapsed into one."""
    out = []
    for event in events:
        if not (event.kind == "delta" and out and out[-1] == "delta"):
            out.append(event.kind)
    return out


# -------------------------------------------------------------- structured output


def test_structured_output_is_parsed_into_a_validated_suggestion():
    suggester, transport, _ = build(reply(VALID))
    result = suggest_menu("main", PAGES, suggester, CURRENT)

    assert [(i.page_id, i.title, i.action) for i in result.items] == [
        (1, "Home", "keep"),
        (2, "About us", "rename"),
        (3, "Services", "add"),
    ]
    assert result.confidence == 0.8
    assert result.reasoning == "Sections first."
    assert len(transport.requests) == 1


def test_json_schema_is_sent_for_constrained_decoding():
    suggester, transport, _ = build(reply(VALID))
    run(suggester)

    fmt = transport.bodies[0]["response_format"]
    assert fmt["type"] == "json_schema"
    assert fmt["json_schema"]["strict"] is True
    schema = fmt["json_schema"]["schema"]
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == {"items", "confidence", "reasoning"}
    item_schema = schema["$defs"]["ItemOut"]
    assert item_schema["properties"]["action"]["enum"] == ["keep", "add", "rename"]
    # one nesting level is part of the schema: a child has no `children`
    assert "children" not in schema["$defs"]["ChildOut"]["properties"]


# --------------------------------------------------------- self-correction loop


@pytest.mark.parametrize(
    ("bad", "hint"),
    [
        ("{not json", "json"),  # invalid JSON
        (answer(item(2, "About", "delete")), "action"),  # schema: enum
        (answer(item(2, "About", "keep"), confidence=7), "confidence"),  # schema: range
        (answer(item(4, "Draft", "add")), "hidden_page"),  # invariant: page not live
        (answer(item(3, "Services", "keep")), "action_mismatch"),  # invariant: not in menu
    ],
    ids=["invalid-json", "bad-enum", "out-of-range", "draft-page", "action-mismatch"],
)
def test_validation_retry_feeds_the_error_back_and_recovers(bad, hint):
    suggester, transport, _ = build(reply(bad), reply(VALID))
    events = run(suggester)

    assert kinds(events) == ["delta", "retry", "delta", "done"]
    retry = next(e for e in events if e.kind == "retry")
    assert retry.data["attempt"] == 1
    assert hint in retry.data["error"].lower()

    second = transport.bodies[1]["messages"]
    assert second[-2] == {"role": "assistant", "content": bad}
    assert second[-1]["role"] == "user"
    assert "rejected" in second[-1]["content"]
    assert events[-1].suggestion.items[2].title == "Services"


def test_validation_retries_are_bounded():
    suggester, transport, _ = build(reply("{}"), reply("[]"), reply("nope"))
    with pytest.raises(LLMContractError) as exc:
        run(suggester)

    assert exc.value.code == "invalid_output"
    assert len(transport.requests) == 3  # 1 attempt + 2 corrections


def test_refusal_is_a_typed_error_without_retry():
    suggester, transport, _ = build(reply(refusal="I can't help with that."))
    with pytest.raises(LLMContractError) as exc:
        run(suggester)
    assert exc.value.code == "refusal"
    assert len(transport.requests) == 1


def test_truncated_answer_is_a_typed_error_without_retry():
    suggester, transport, _ = build(reply('{"items": [', finish_reason="length"))
    with pytest.raises(LLMContractError) as exc:
        run(suggester)
    assert exc.value.code == "truncated"
    assert len(transport.requests) == 1


# ------------------------------------------------------------------ tool calling


def test_valid_tool_call_runs_and_its_result_goes_back_to_the_model():
    call = ("call_1", "get_menu", '{"slug": "main"}')
    suggester, transport, tool = build(reply(tool_calls=[call]), reply(VALID))
    events = run(suggester)

    assert kinds(events) == ["tool_start", "tool_result", "delta", "done"]
    assert [args.slug for args in tool.calls] == ["main"]
    assert events[1].data == {"name": "get_menu", "ok": True, "chars": len('{"items": []}')}

    first, second = transport.bodies
    assert [t["function"]["name"] for t in first["tools"]] == ["get_menu"]
    assistant_msg, tool_msg = second["messages"][-2:]
    assert assistant_msg["tool_calls"][0]["id"] == "call_1"
    assert tool_msg == {"role": "tool", "tool_call_id": "call_1", "content": '{"items": []}'}


def test_unknown_tool_is_blocked_with_a_structured_error_and_the_loop_continues():
    call = ("call_x", "delete_menu", '{"slug": "main"}')
    suggester, transport, tool = build(reply(tool_calls=[call]), reply(VALID))
    events = run(suggester)

    assert events[-1].kind == "done"
    assert tool.calls == []
    tool_msg = transport.bodies[1]["messages"][-1]
    assert tool_msg["role"] == "tool"
    error = json.loads(tool_msg["content"])
    assert error["error"] == "unknown_tool"
    assert "get_menu" in error["message"]


@pytest.mark.parametrize(
    "arguments",
    ['{"slug": 5}', '{"slug": "main", "sql": "DROP TABLE x"}', "not json", "{}"],
    ids=["wrong-type", "extra-field", "not-json", "missing-field"],
)
def test_invalid_tool_arguments_are_rejected_before_execution(arguments):
    suggester, transport, tool = build(
        reply(tool_calls=[("call_1", "get_menu", arguments)]), reply(VALID)
    )
    run(suggester)

    assert tool.calls == []
    error = json.loads(transport.bodies[1]["messages"][-1]["content"])
    assert error["error"] == "invalid_arguments"
    assert arguments not in json.dumps(error)  # the raw input is not echoed back


def test_max_tool_rounds_then_the_model_must_answer():
    call = [("c", "get_menu", '{"slug": "main"}')]
    suggester, transport, tool = build(
        reply(tool_calls=call), reply(tool_calls=call), reply(VALID), max_tool_rounds=2
    )
    events = run(suggester)

    assert events[-1].kind == "done"
    assert len(tool.calls) == 2
    assert [b["tool_choice"] for b in transport.bodies] == ["auto", "auto", "none"]
    assert events[-1].data["tool_rounds"] == 2


def test_tool_calls_beyond_the_limit_are_a_contract_error():
    call = [("c", "get_menu", '{"slug": "main"}')]
    suggester, transport, tool = build(*[reply(tool_calls=call)] * 3, max_tool_rounds=2)
    with pytest.raises(LLMContractError) as exc:
        run(suggester)

    assert exc.value.code == "tool_rounds_exceeded"
    assert len(transport.requests) == 3
    assert len(tool.calls) == 2  # the third round never runs


def test_long_tool_output_is_truncated():
    big = Recorder(result={"items": ["x" * 500]})
    registry = ToolRegistry([Tool("get_menu", "", SlugArgs, big)], max_output_chars=100)
    suggester, transport, _ = build(
        reply(tool_calls=[("c", "get_menu", '{"slug": "main"}')]), reply(VALID), tools=registry
    )
    run(suggester)

    content = transport.bodies[1]["messages"][-1]["content"]
    assert content.endswith("chars]")
    assert "[truncated" in content
    assert len(content) < 150


def test_a_crashing_tool_returns_an_error_instead_of_raising():
    def boom(_args):
        raise RuntimeError("db is down: postgres://user:pw@host")

    registry = ToolRegistry([Tool("get_menu", "", SlugArgs, boom)])
    suggester, transport, _ = build(
        reply(tool_calls=[("c", "get_menu", '{"slug": "main"}')]), reply(VALID), tools=registry
    )
    run(suggester)

    content = transport.bodies[1]["messages"][-1]["content"]
    assert json.loads(content)["error"] == "tool_failed"
    assert "postgres://" not in content


# --------------------------------------------------------------------- streaming


def test_events_stream_in_order_before_the_final_result():
    call = ("call_1", "get_menu", '{"slug": "main"}')
    suggester, _, _ = build(reply(tool_calls=[call]), reply(VALID))
    stream = stream_menu_suggestion("main", PAGES, suggester, CURRENT)

    first = next(stream)  # available before the model has finished
    assert first.kind == "tool_start"
    rest = list(stream)
    deltas = [e.data["text"] for e in rest if e.kind == "delta"]
    assert len(deltas) > 1
    assert "".join(deltas) == VALID
    assert rest[-1].kind == "done"
    assert rest[-1].data["llm_calls"] == 2

"""Offline fakes for the LLM adapter: OpenAI-style SSE replies over `httpx.MockTransport`."""

from __future__ import annotations

import json

import httpx

from assistant.infrastructure.llm.client import ChatClient
from assistant.infrastructure.llm.settings import LLMSettings

FAKE_KEY = "sk-test-DO-NOT-LEAK-0123456789abcdef"
MODEL = "test-model"


def settings(**overrides) -> LLMSettings:
    values = {
        "base_url": "https://llm.test/v1",
        "api_key": FAKE_KEY,
        "model": MODEL,
        "timeout_seconds": 7,
        "max_tokens": 256,
        "max_retries": 2,
        "max_tool_rounds": 3,
    }
    values.update(overrides)
    return LLMSettings(**values)


def _sse(chunks: list[dict]) -> bytes:
    lines = [f"data: {json.dumps(chunk)}\n\n" for chunk in chunks]
    return ("".join(lines) + "data: [DONE]\n\n").encode()


def reply(
    content: str | None = None,
    *,
    tool_calls: list[tuple[str, str, str]] = (),
    refusal: str | None = None,
    finish_reason: str | None = None,
    usage: tuple[int, int] = (12, 34),
) -> httpx.Response:
    """A streamed chat completion: content split into deltas, tool-call arguments in 2 parts."""
    chunks: list[dict] = []

    def add(delta: dict, finish: str | None = None) -> None:
        chunks.append(
            {"model": MODEL, "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}
        )

    if content:
        middle = len(content) // 2
        add({"role": "assistant", "content": content[:middle]})
        add({"content": content[middle:]})
    if refusal:
        add({"refusal": refusal})
    for index, (call_id, name, arguments) in enumerate(tool_calls):
        half = len(arguments) // 2
        first = {"index": index, "id": call_id, "type": "function"}
        add({"tool_calls": [{**first, "function": {"name": name, "arguments": arguments[:half]}}]})
        add({"tool_calls": [{"index": index, "function": {"arguments": arguments[half:]}}]})
    add({}, finish_reason or ("tool_calls" if tool_calls else "stop"))
    chunks.append(
        {
            "model": MODEL,
            "choices": [],
            "usage": {"prompt_tokens": usage[0], "completion_tokens": usage[1]},
        }
    )
    return httpx.Response(200, content=_sse(chunks), headers={"content-type": "text/event-stream"})


class ScriptedTransport(httpx.MockTransport):
    """Returns the scripted responses in order (an Exception item is raised instead)."""

    def __init__(self, *script: httpx.Response | Exception):
        self.script = list(script)
        self.requests: list[httpx.Request] = []
        super().__init__(self._handle)

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if not self.script:
            raise AssertionError("the fake LLM received an unexpected extra request")
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    @property
    def bodies(self) -> list[dict]:
        return [json.loads(request.content) for request in self.requests]


def make_client(
    *script, sleeps: list | None = None, **overrides
) -> tuple[ChatClient, ScriptedTransport]:
    transport = ScriptedTransport(*script)
    recorder = sleeps if sleeps is not None else []
    client = ChatClient(settings(**overrides), transport=transport, sleep=recorder.append)
    return client, transport

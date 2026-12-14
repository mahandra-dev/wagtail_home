"""`manage.py suggest_menu` end to end, offline: real tools and DB, scripted model."""

import io
import json

import pytest
from django.core.management import CommandError, call_command

from assistant.infrastructure.llm.client import ChatClient
from assistant.infrastructure.llm.suggester import OpenAICompatSuggester
from assistant.infrastructure.llm.tools import default_registry
from assistant.management.commands import suggest_menu as command
from tests.assistant.llm.fakes import ScriptedTransport, reply, settings

pytestmark = pytest.mark.django_db


def use_model(monkeypatch, *script):
    transport = ScriptedTransport(*script)
    suggester = OpenAICompatSuggester(
        ChatClient(settings(), transport=transport, sleep=lambda _: None),
        default_registry(),
        max_tool_rounds=3,
    )
    monkeypatch.setattr(command, "build_suggester", lambda: suggester)
    return transport


def test_streams_tools_and_prints_the_validated_suggestion(monkeypatch, seeded):
    about, services = seeded["about"].pk, seeded["services"].pk
    final = json.dumps(
        {
            "items": [
                {"page_id": about, "title": "About us", "action": "rename", "children": []},
                {"page_id": services, "title": "Services", "action": "keep", "children": []},
            ],
            "confidence": 0.9,
            "reasoning": "Short labels.",
        }
    )
    transport = use_model(
        monkeypatch, reply(tool_calls=[("c1", "get_menu", '{"slug": "main"}')]), reply(final)
    )
    out = io.StringIO()
    call_command("suggest_menu", "main", stdout=out)

    text = out.getvalue()
    assert '-> tool get_menu({"slug": "main"})' in text
    assert "<- get_menu: ok" in text
    assert f"[rename] About us (page {about})" in text
    assert "confidence 0.90" in text
    tool_msg = transport.bodies[1]["messages"][-1]
    assert "Web Design" in tool_msg["content"]  # the real menu went back to the model


def test_contract_error_becomes_a_command_error(monkeypatch, seeded):
    use_model(monkeypatch, reply(refusal="No."))
    with pytest.raises(CommandError, match=r"\[refusal\]"):
        call_command("suggest_menu", "main", stdout=io.StringIO())

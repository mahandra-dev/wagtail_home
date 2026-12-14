"""Transport tests for `ChatClient`: streaming, retries, timeouts, limits and safe logging."""

import logging

import httpx
import pytest

from assistant.domain.errors import LLMRequestError, LLMUnavailableError
from tests.assistant.llm.fakes import FAKE_KEY, MODEL, make_client, reply

MESSAGES = [{"role": "user", "content": "SECRET-PROMPT-TEXT"}]


def run(client, **kwargs):
    items = list(client.stream_chat(MESSAGES, **kwargs))
    return [i for i in items if isinstance(i, str)], items[-1]


def test_streams_deltas_then_result_with_usage():
    client, _ = make_client(reply('{"a": 1}', usage=(11, 22)))
    deltas, result = run(client)

    assert len(deltas) == 2  # content arrives in pieces, not at once
    assert "".join(deltas) == result.content == '{"a": 1}'
    assert result.finish_reason == "stop"
    assert (result.model, result.input_tokens, result.output_tokens) == (MODEL, 11, 22)
    assert result.latency_ms >= 0


def test_request_carries_model_max_tokens_stream_and_auth():
    client, transport = make_client(reply("{}"))
    fmt = {"type": "json_schema", "json_schema": {"name": "x", "schema": {}}}
    run(client, tools=[{"type": "function"}], tool_choice="auto", response_format=fmt)

    (request,), (body,) = transport.requests, transport.bodies
    assert request.url == "https://llm.test/v1/chat/completions"
    assert request.headers["Authorization"] == f"Bearer {FAKE_KEY}"
    assert body["model"] == MODEL
    assert body["max_tokens"] == 256  # LLM10: always bounded
    assert body["stream"] is True
    assert body["response_format"] == fmt
    assert body["tool_choice"] == "auto"


def test_no_auth_header_without_key():
    client, transport = make_client(reply("{}"), api_key=None)
    run(client)
    assert "Authorization" not in transport.requests[0].headers


def test_explicit_connect_and_read_timeouts():
    client, _ = make_client(timeout_seconds=7)
    timeout = client._http.timeout
    assert (timeout.connect, timeout.read) == (5.0, 7.0)


def test_tool_call_arguments_are_assembled_from_chunks():
    client, _ = make_client(reply(tool_calls=[("call_1", "get_menu", '{"slug": "main"}')]))
    _, result = run(client)

    (call,) = result.tool_calls
    assert (call.id, call.name, call.arguments) == ("call_1", "get_menu", '{"slug": "main"}')
    assert result.finish_reason == "tool_calls"


def test_refusal_is_reported():
    client, _ = make_client(reply(refusal="I can't help with that."))
    _, result = run(client)
    assert result.refusal == "I can't help with that."


# ------------------------------------------------------------------------- retries


@pytest.mark.parametrize(
    "failure",
    [
        httpx.Response(429),
        httpx.Response(500),
        httpx.Response(503),
        httpx.ConnectError("connection refused"),
        httpx.ReadTimeout("read timed out"),
    ],
    ids=["429", "500", "503", "connect-error", "read-timeout"],
)
def test_transient_failure_is_retried(failure):
    sleeps = []
    client, transport = make_client(failure, reply("{}"), sleeps=sleeps)
    _, result = run(client)

    assert result.content == "{}"
    assert len(transport.requests) == 2
    assert sleeps == [0.5]


def test_backoff_is_exponential_and_bounded_by_max_retries():
    sleeps = []
    client, transport = make_client(
        httpx.Response(503), httpx.Response(503), httpx.Response(503), sleeps=sleeps
    )
    with pytest.raises(LLMUnavailableError) as exc:
        run(client)

    assert exc.value.code == "http_503"
    assert len(transport.requests) == 3  # 1 + max_retries
    assert sleeps == [0.5, 1.0]


def test_retry_after_header_is_honoured():
    sleeps = []
    client, _ = make_client(
        httpx.Response(429, headers={"Retry-After": "3"}), reply("{}"), sleeps=sleeps
    )
    run(client)
    assert sleeps == [3.0]


@pytest.mark.parametrize("status", [400, 401, 403, 404, 422])
def test_client_errors_fail_fast_without_retry(status):
    sleeps = []
    client, transport = make_client(
        httpx.Response(status, json={"error": {"message": "bad thing"}}), sleeps=sleeps
    )
    with pytest.raises(LLMRequestError) as exc:
        run(client)

    assert exc.value.code == f"http_{status}"
    assert len(transport.requests) == 1
    assert sleeps == []


def test_400_reports_the_provider_message():
    client, _ = make_client(httpx.Response(400, json={"error": {"message": "Invalid schema"}}))
    with pytest.raises(LLMRequestError, match="Invalid schema"):
        run(client)


def test_401_does_not_echo_the_provider_body():
    body = {"error": {"message": f"Incorrect API key provided: {FAKE_KEY}"}}
    client, _ = make_client(httpx.Response(401, json=body))
    with pytest.raises(LLMRequestError) as exc:
        run(client)
    assert FAKE_KEY not in str(exc.value)
    assert "LLM_API_KEY" in str(exc.value)


def test_malformed_stream_is_a_typed_error():
    broken = httpx.Response(200, content=b"data: {not json\n\n")
    client, _ = make_client(broken)
    with pytest.raises(LLMUnavailableError) as exc:
        run(client)
    assert exc.value.code == "bad_stream"


# ------------------------------------------------------------------------- logging


def test_log_has_model_latency_tokens_but_no_key_or_prompt(caplog):
    client, _ = make_client(httpx.Response(500), reply("{}", usage=(11, 22)))
    with caplog.at_level(logging.INFO, logger="assistant.llm"):
        run(client)

    assert f"model={MODEL}" in caplog.text
    assert "latency_ms=" in caplog.text
    assert "input_tokens=11 output_tokens=22" in caplog.text
    assert "retry_in=0.5s" in caplog.text
    assert FAKE_KEY not in caplog.text
    assert "SECRET-PROMPT-TEXT" not in caplog.text

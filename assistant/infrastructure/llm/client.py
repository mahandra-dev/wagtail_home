"""Streaming client for an OpenAI-compatible `/chat/completions` endpoint (OpenAI, Ollama, ...).

Transport rules:
- explicit connect / read timeouts;
- bounded retries with exponential backoff, only for transient failures (429, 5xx, network,
  timeouts) and only before the response stream starts; 400 / 401 / 403 fail at once;
- `max_tokens` is always sent (LLM10);
- one log line per call with model, latency and token usage; never the key or the prompt.
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

import httpx

from assistant.domain.errors import LLMRequestError, LLMUnavailableError
from assistant.infrastructure.llm.settings import LLMSettings

logger = logging.getLogger("assistant.llm")

CONNECT_TIMEOUT_SECONDS = 5.0
BACKOFF_BASE_SECONDS = 0.5
BACKOFF_MAX_SECONDS = 8.0
ERROR_DETAIL_CHARS = 300


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: str  # raw JSON text from the model: untrusted


@dataclass
class ChatResult:
    content: str = ""
    refusal: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    finish_reason: str | None = None
    model: str = ""
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_ms: int = 0


def _is_transient(status: int) -> bool:
    return status == 429 or status >= 500


def _retry_delay(attempt: int, retry_after: str | None) -> float:
    delay = min(BACKOFF_BASE_SECONDS * 2**attempt, BACKOFF_MAX_SECONDS)
    if retry_after and retry_after.isdigit():
        delay = max(delay, min(float(retry_after), BACKOFF_MAX_SECONDS))
    return delay


class ChatClient:
    def __init__(
        self,
        settings: LLMSettings,
        *,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.settings = settings
        self._sleep = sleep
        headers = {"Accept": "text/event-stream"}
        if settings.api_key is not None:
            headers["Authorization"] = f"Bearer {settings.api_key.get_secret_value()}"
        self._http = httpx.Client(
            base_url=str(settings.base_url).rstrip("/"),
            headers=headers,
            timeout=httpx.Timeout(
                settings.timeout_seconds,
                connect=min(CONNECT_TIMEOUT_SECONDS, settings.timeout_seconds),
            ),
            transport=transport,
        )

    def stream_chat(
        self,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str | None = None,
        response_format: dict[str, Any] | None = None,
    ) -> Iterator[str | ChatResult]:
        """Yield content deltas (`str`) as they arrive, then one final `ChatResult`."""
        body: dict[str, Any] = {
            "model": self.settings.model,
            "messages": messages,
            "max_tokens": self.settings.max_tokens,
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if tools:
            body["tools"] = tools
        if tool_choice:
            body["tool_choice"] = tool_choice
        if response_format:
            body["response_format"] = response_format

        started = time.perf_counter()
        response = self._open(body)
        result = ChatResult(model=self.settings.model)
        try:
            yield from self._read_stream(response, result)
        except httpx.TransportError as exc:  # the stream broke after it started: no retry
            raise LLMUnavailableError("stream_interrupted", type(exc).__name__) from None
        except json.JSONDecodeError:
            raise LLMUnavailableError("bad_stream", "Malformed stream chunk.") from None
        finally:
            response.close()
        result.latency_ms = round((time.perf_counter() - started) * 1000)
        logger.info(
            "llm call model=%s latency_ms=%d input_tokens=%s output_tokens=%s "
            "finish_reason=%s tool_calls=%d",
            result.model,
            result.latency_ms,
            result.input_tokens,
            result.output_tokens,
            result.finish_reason,
            len(result.tool_calls),
        )
        yield result

    def _open(self, body: dict[str, Any]) -> httpx.Response:
        """POST with retries for transient failures; return a 200 response not yet read."""
        attempts = self.settings.max_retries + 1
        for attempt in range(attempts):
            last = attempt == attempts - 1
            try:
                request = self._http.build_request("POST", "/chat/completions", json=body)
                response = self._http.send(request, stream=True)
            except httpx.TransportError as exc:  # connect errors, timeouts, protocol errors
                if last:
                    raise LLMUnavailableError("network", type(exc).__name__) from None
                self._backoff(attempt, None, type(exc).__name__)
                continue

            if response.status_code == 200:
                return response
            status = response.status_code
            if _is_transient(status):
                retry_after = response.headers.get("Retry-After")
                response.close()
                if last:
                    raise LLMUnavailableError(f"http_{status}", f"Provider returned {status}.")
                self._backoff(attempt, retry_after, f"http_{status}")
                continue
            detail = self._error_detail(response)
            raise LLMRequestError(f"http_{status}", f"Provider rejected the request: {detail}")
        raise AssertionError("unreachable")  # pragma: no cover

    def _backoff(self, attempt: int, retry_after: str | None, reason: str) -> None:
        delay = _retry_delay(attempt, retry_after)
        logger.warning("llm transient error=%s attempt=%d retry_in=%.1fs", reason, attempt, delay)
        self._sleep(delay)

    @staticmethod
    def _error_detail(response: httpx.Response) -> str:
        """Provider error message for 4xx, without echoing auth details."""
        status = response.status_code
        try:
            if status in (401, 403):
                return f"{status} (check LLM_API_KEY / access to the model)"
            response.read()
            message = response.json().get("error", {}).get("message", "")
            return f"{status} {str(message)[:ERROR_DETAIL_CHARS]}".strip()
        except (ValueError, AttributeError, httpx.HTTPError):
            return str(status)
        finally:
            response.close()

    @staticmethod
    def _read_stream(response: httpx.Response, result: ChatResult) -> Iterator[str]:
        calls: dict[int, ToolCall] = {}
        refusal: list[str] = []
        content: list[str] = []
        for line in response.iter_lines():
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            chunk = json.loads(data)
            if chunk.get("model"):
                result.model = chunk["model"]
            usage = chunk.get("usage")
            if usage:
                result.input_tokens = usage.get("prompt_tokens")
                result.output_tokens = usage.get("completion_tokens")
            for choice in chunk.get("choices") or []:
                delta = choice.get("delta") or {}
                if delta.get("content"):
                    content.append(delta["content"])
                    yield delta["content"]
                if delta.get("refusal"):
                    refusal.append(delta["refusal"])
                for part in delta.get("tool_calls") or []:
                    call = calls.setdefault(part.get("index", 0), ToolCall("", "", ""))
                    function = part.get("function") or {}
                    call.id = part.get("id") or call.id
                    call.name += function.get("name") or ""
                    call.arguments += function.get("arguments") or ""
                if choice.get("finish_reason"):
                    result.finish_reason = choice["finish_reason"]
        result.content = "".join(content)
        result.refusal = "".join(refusal) or None
        result.tool_calls = [calls[i] for i in sorted(calls)]

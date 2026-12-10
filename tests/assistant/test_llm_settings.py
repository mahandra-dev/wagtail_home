"""Negative tests: a misconfigured LLM key must not leak into errors, repr or logs."""

import logging

import pytest
from pydantic import ValidationError
from pydantic_settings import SettingsConfigDict

from assistant.infrastructure.llm.settings import LLMSettings

FAKE_KEY = "sk-test-DO-NOT-LEAK-0123456789abcdef"


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in (
        "BASE_URL",
        "API_KEY",
        "MODEL",
        "TIMEOUT_SECONDS",
        "MAX_TOKENS",
        "MAX_RETRIES",
        "MAX_TOOL_ROUNDS",
    ):
        monkeypatch.delenv(f"LLM_{name}", raising=False)


def test_defaults_need_no_key():
    settings = LLMSettings()
    assert settings.api_key is None
    assert str(settings.base_url) == "http://localhost:11434/v1"


def test_empty_key_from_env_example_means_no_key(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "")
    assert LLMSettings().api_key is None


def test_key_from_env_is_masked_in_repr_str_and_logs(monkeypatch, caplog):
    monkeypatch.setenv("LLM_API_KEY", FAKE_KEY)
    settings = LLMSettings()

    with caplog.at_level(logging.INFO):
        logging.getLogger("assistant").info("llm settings: %s / %r", settings, settings)

    assert settings.api_key.get_secret_value() == FAKE_KEY
    assert FAKE_KEY not in repr(settings)
    assert FAKE_KEY not in str(settings)
    assert FAKE_KEY not in settings.model_dump_json()
    assert FAKE_KEY not in caplog.text


def test_invalid_key_error_does_not_contain_the_key(monkeypatch, caplog):
    monkeypatch.setenv("LLM_API_KEY", FAKE_KEY + " \n")  # copy-paste mistake

    with pytest.raises(ValidationError) as exc, caplog.at_level(logging.ERROR):
        try:
            LLMSettings()
        except ValidationError:
            logging.getLogger("assistant").exception("bad llm config")
            raise

    assert "whitespace" in str(exc.value)
    assert FAKE_KEY not in str(exc.value)
    assert FAKE_KEY not in repr(exc.value)
    assert FAKE_KEY not in caplog.text


def test_error_on_another_field_does_not_echo_the_key(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", FAKE_KEY)
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "-1")

    with pytest.raises(ValidationError) as exc:
        LLMSettings()

    assert "timeout_seconds" in str(exc.value)
    assert FAKE_KEY not in str(exc.value)


def test_masking_is_what_protects_the_key(monkeypatch):
    """Guards the guard: without `hide_input_in_errors` the same error would leak the key."""

    class LeakySettings(LLMSettings):
        model_config = SettingsConfigDict(hide_input_in_errors=False)

    monkeypatch.setenv("LLM_API_KEY", FAKE_KEY + " ")
    with pytest.raises(ValidationError) as exc:
        LeakySettings()
    assert FAKE_KEY in str(exc.value)

"""LLM client configuration from `LLM_*` environment variables.

The API key is a `SecretStr`, and `hide_input_in_errors` keeps raw input values (the key
included) out of validation errors, so a misconfiguration cannot leak it to logs.
"""

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="LLM_", env_ignore_empty=True, extra="ignore", hide_input_in_errors=True
    )

    base_url: AnyHttpUrl = AnyHttpUrl("http://localhost:11434/v1")
    api_key: SecretStr | None = None
    model: str = Field(default="qwen2.5:7b", min_length=1, max_length=100)
    timeout_seconds: float = Field(default=30.0, gt=0, le=120)
    max_tokens: int = Field(default=1024, ge=1, le=8192)

    @field_validator("api_key")
    @classmethod
    def _no_whitespace(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and any(ch.isspace() for ch in value.get_secret_value()):
            raise ValueError("API key must not contain whitespace (copy-paste error?)")
        return value

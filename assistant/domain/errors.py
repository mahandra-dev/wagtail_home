"""Typed domain errors. Messages never contain secrets or raw model output."""


class SuggestionRejected(ValueError):
    """A suggestion broke a guardrail. `code` is stable and machine-readable."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


class LLMError(Exception):
    """Base for failures of the AI model behind a port. `code` is stable."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


class LLMUnavailableError(LLMError):
    """Transient failure (timeouts, 429, 5xx, network) that persisted after the retries."""


class LLMRequestError(LLMError):
    """The provider refused the request (400/401/403/...); retrying cannot help."""


class LLMContractError(LLMError):
    """The model answered, but not with a valid result: refusal, truncation, invalid output
    after the self-correction retries, or the tool-round budget exhausted."""

"""Typed domain errors."""


class SuggestionRejected(ValueError):
    """A suggestion broke a guardrail. `code` is stable and machine-readable."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code

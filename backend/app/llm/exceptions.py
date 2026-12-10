class LLMError(Exception):
    """Base exception raised for errors occurring during LLM generation."""


class LLMRateLimitError(LLMError):
    """Exception raised when the LLM service exceeds rate limits (HTTP 429 / quota)."""


class LLMTransientError(LLMError):
    """Retryable provider error (5xx, timeouts, transient connection drops)."""

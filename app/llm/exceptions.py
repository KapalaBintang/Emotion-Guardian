class LLMError(Exception):
    """Base exception raised for errors occurring during LLM generation."""
    pass

class LLMRateLimitError(LLMError):
    """Exception raised when the LLM service exceeds rate limits (ResourceExhausted)."""
    pass

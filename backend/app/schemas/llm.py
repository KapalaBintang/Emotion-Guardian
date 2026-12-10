from pydantic import BaseModel


class LLMResponse(BaseModel):
    """Structured object representing the LLM's response."""

    response: str
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    latency_ms: float | None = None
    estimated_cost_usd: float | None = None

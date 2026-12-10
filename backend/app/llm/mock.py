"""
Mock LLM provider for offline demos and automated testing.

Satisfies the LLMProvider protocol without requiring OPENROUTER_API_KEY or
external network calls. For demos and testing only.
"""
import logging

from app.llm.base import LLMProvider
from app.models.memory import Memory
from app.schemas.decision import DecisionResult
from app.schemas.llm import LLMResponse

logger = logging.getLogger(__name__)

_LEVEL_RESPONSES: dict[int, str] = {
    1: "[MOCK] Sounds calm and steady. Let me know what you want to work through next.",
    2: "[MOCK] I hear some mild frustration there. Let us break the problem into one small step.",
    3: "[MOCK] Tension is rising a bit. Pause for a moment, and let us look at the blocker calmly.",
    4: "[MOCK] Your anger level is high. Step back for a slow breath before reacting further.",
}


class MockLLMService(LLMProvider):
    """Deterministic offline LLM stub for demo/testing without an API key."""

    async def chat(
        self,
        transcript: str,
        emotion: str,
        level: int,
        decision: DecisionResult | None = None,
        history: list[Memory] | None = None,
    ) -> LLMResponse:
        response_text = _LEVEL_RESPONSES.get(
            level,
            "[MOCK] Take a quick pause and reset before continuing.",
        )
        logger.info(
            "mock_llm_response emotion=%s anger_level=%s history_turns=%s",
            emotion,
            level,
            len(history or []),
        )
        return LLMResponse(
            response=response_text,
            prompt_tokens=0,
            completion_tokens=0,
            latency_ms=1.0,
            estimated_cost_usd=0.0,
        )

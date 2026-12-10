"""
LLM provider abstraction for the Emotion Guardian pipeline.

Any class that implements the `chat()` method with the correct signature
satisfies this protocol and can be injected into AIService without changes.
"""
from typing import Protocol, runtime_checkable

from app.models.memory import Memory
from app.schemas.decision import DecisionResult
from app.schemas.llm import LLMResponse


@runtime_checkable
class LLMProvider(Protocol):
    """
    Structural interface for LLM provider services.

    Implementing this protocol is sufficient — no inheritance required.
    AIService depends on this interface, not on any concrete provider class.
    This makes it trivial to swap OpenRouter for any other backend.
    """

    async def chat(
        self,
        transcript: str,
        emotion: str,
        level: int,
        decision: DecisionResult | None = None,
        history: list[Memory] | None = None,
    ) -> LLMResponse:
        """
        Generates a calming response given the user's context.

        Args:
            transcript (str): The user's transcribed speech.
            emotion (str): Detected emotion label (e.g. "anger", "neutral").
            level (int): Anger level on a 1–5 scale.
            decision (DecisionResult | None): Optional decision context.

        Returns:
            LLMResponse: Structured response with text and optional token usage.

        Raises:
            LLMRateLimitError: On HTTP 429 / quota exceeded.
            LLMError: On any other provider-level failure.
        """
        ...

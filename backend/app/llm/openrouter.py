"""
OpenRouter LLM provider implementation for Emotion Guardian.

Uses LangChain's ChatOpenAI with OpenRouter's OpenAI-compatible API endpoint.
Tenacity handles retries for transient errors; rate-limit (429) errors fail immediately.
"""
import logging

from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate
from langchain_openai import ChatOpenAI
from tenacity import (
    retry,
    retry_if_not_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config import get_settings
from app.llm.base import LLMProvider
from app.llm.exceptions import LLMError, LLMRateLimitError
from app.prompts.emotion import EMOTION_GUARDIAN_SYSTEM_PROMPT
from app.schemas.decision import DecisionResult
from app.schemas.llm import LLMResponse
from time import perf_counter

logger = logging.getLogger(__name__)

# HTTP status codes that must NOT be retried — fail immediately.
_NO_RETRY_STATUS_CODES = frozenset({"400", "401", "403", "404", "429"})


def _is_non_retryable(exc: BaseException) -> bool:
    """Returns True if the exception is a non-retryable client error."""
    err = str(exc).lower()
    return (
        any(code in str(exc) for code in _NO_RETRY_STATUS_CODES)
        or "rate" in err
        or "quota" in err
        or "resource exhausted" in err
        or "unauthorized" in err
        or "forbidden" in err
        or "not found" in err
    )


class OpenRouterService(LLMProvider):
    """
    LLM provider that routes requests through OpenRouter's API.

    OpenRouter exposes an OpenAI-compatible REST endpoint, so we use
    LangChain's ChatOpenAI with a custom base_url. This means the prompt
    pipeline, retry logic, and response schema are identical to what we
    would use with any other OpenAI-compatible provider.

    Satisfies the LLMProvider protocol — no inheritance required.
    """

    def __init__(self) -> None:
        """
        Initialises OpenRouterService from application settings.

        Raises:
            ValueError: If OPENROUTER_API_KEY is not configured.
        """
        settings = get_settings()

        self._llm = ChatOpenAI(
            model=settings.openrouter_model,
            api_key=settings.openrouter_api_key,
            base_url="https://openrouter.ai/api/v1",
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
            # Disable the HTTP client's own retry so tenacity is the sole
            # retry controller. Without this, the SDK silently retries before
            # our LLMRateLimitError fast-fail logic can intercept the 429.
            max_retries=0,
        )

        self._prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(EMOTION_GUARDIAN_SYSTEM_PROMPT),
            ("human", "User Transcript: {transcript}\nDetected Emotion: {emotion}\nAnger Level: {level}\nDecision Context: {decision}"),
        ])

        self._chain = self._prompt | self._llm

    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=10),
        stop=stop_after_attempt(3),
        # Only retry transient 5xx / timeout / connection errors.
        # 4xx errors (including 429 rate limit) must fail immediately.
        retry=retry_if_not_exception_type((LLMRateLimitError, LLMError)),
        reraise=True,
    )
    def chat(
        self, transcript: str, emotion: str, level: int, decision: DecisionResult | None = None
    ) -> LLMResponse:
        """
        Sends the interaction context to OpenRouter and returns a structured response.

        Args:
            transcript (str): The user's transcribed speech.
            emotion (str): The detected emotion label.
            level (int): The anger level (1–5).
            decision (DecisionResult | None): Optional decision context to enforce warnings.

        Returns:
            LLMResponse: Structured response with text and token usage.

        Raises:
            LLMRateLimitError: On HTTP 429 or quota exhaustion (not retried).
            LLMError: On any other non-transient provider error (not retried).
        """
        try:
            logger.info(f"Generating LLM response — Emotion: {emotion}, Level: {level}")
            
            decision_text = "None"
            if decision:
                decision_text = f"Warning Level {decision.warning_level}. Action: {decision.punishment_type}."

            start = perf_counter()

            response = self._chain.invoke({
                "transcript": transcript,
                "emotion": emotion,
                "level": level,
                "decision": decision_text
            })

            elapsed = perf_counter() - start

            logger.info(f"OpenRouter latency : {elapsed:.2f} s")

            token_usage = response.response_metadata.get("token_usage", {})

            logger.info("LLM response generated successfully.")
            return LLMResponse(
                response=response.content.strip(),
                prompt_tokens=token_usage.get("prompt_tokens"),
                completion_tokens=token_usage.get("completion_tokens"),
            )

        except Exception as e:
            err_str = str(e)
            if "429" in err_str or "quota" in err_str.lower() or "resource exhausted" in err_str.lower():
                logger.error(f"Rate limit exceeded: {e}")
                raise LLMRateLimitError("Rate limit exceeded. Please retry later.") from e
            if any(code in err_str for code in {"400", "401", "403", "404"}):
                logger.error(f"Non-retryable client error: {e}")
                raise LLMError(f"Provider error (non-retryable): {e}") from e
            logger.error(f"LLM error: {e}")
            raise LLMError(f"Failed to generate response: {e}") from e

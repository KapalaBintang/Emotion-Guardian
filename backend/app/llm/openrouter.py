"""
OpenRouter LLM provider implementation for Emotion Guardian.

Uses LangChain's ChatOpenAI with OpenRouter's OpenAI-compatible API endpoint
and an async httpx client. Tenacity retries transient errors (5xx, timeouts,
network failures); 4xx client errors and 429 rate limits fail immediately.
"""
import logging
from time import perf_counter

import httpx
from langchain_openai import ChatOpenAI
from pydantic import SecretStr
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config import get_settings
from app.llm.base import LLMProvider
from app.llm.context import ConversationContextBuilder
from app.llm.exceptions import LLMError, LLMRateLimitError, LLMTransientError
from app.models.memory import Memory
from app.prompts.emotion import EMOTION_GUARDIAN_SYSTEM_PROMPT
from app.schemas.decision import DecisionResult
from app.schemas.llm import LLMResponse

logger = logging.getLogger(__name__)

# HTTP 4xx client errors that must fail fast without retrying.
_NON_RETRYABLE_CLIENT_CODES = ("400", "401", "403", "404")


def _extract_status_code(exc: BaseException) -> int | None:
    """Best-effort extraction of an HTTP status code from SDK/httpx exceptions."""
    status = getattr(exc, "status_code", None)
    if isinstance(status, int):
        return status
    response = getattr(exc, "response", None)
    if response is not None and isinstance(getattr(response, "status_code", None), int):
        return response.status_code
    return None


def _estimate_cost_usd(
    prompt_tokens: int | None,
    completion_tokens: int | None,
    price_per_1k_input: float | None,
    price_per_1k_output: float | None,
) -> float | None:
    """Computes estimated request cost only when both price env vars and token counts are present."""
    if (
        price_per_1k_input is None
        or price_per_1k_output is None
        or prompt_tokens is None
        or completion_tokens is None
    ):
        return None
    cost = (prompt_tokens / 1000.0) * price_per_1k_input + (
        completion_tokens / 1000.0
    ) * price_per_1k_output
    return round(cost, 8)


class OpenRouterService(LLMProvider):
    """
    LLM provider that routes requests through OpenRouter's OpenAI-compatible API.
    Satisfies the LLMProvider protocol.
    """

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.openrouter_api_key:
            raise ValueError("OPENROUTER_API_KEY must be set when using OpenRouterService.")

        self._model_name = settings.openrouter_model
        self._price_in = settings.llm_price_per_1k_input
        self._price_out = settings.llm_price_per_1k_output

        self._http_client = httpx.AsyncClient(
            limits=httpx.Limits(max_keepalive_connections=5, max_connections=10),
            timeout=httpx.Timeout(
                settings.llm_timeout_s,
                connect=settings.llm_connect_timeout_s,
            ),
        )

        self._llm = ChatOpenAI(
            model=settings.openrouter_model,
            api_key=SecretStr(settings.openrouter_api_key),
            base_url=settings.openrouter_base_url,
            temperature=settings.llm_temperature,
            max_completion_tokens=settings.llm_max_tokens,
            max_retries=0,
            http_async_client=self._http_client,
        )

    async def aclose(self) -> None:
        """Closes the underlying async HTTP connection pool."""
        await self._http_client.aclose()

    @retry(
        wait=wait_exponential(multiplier=1, min=1, max=8),
        stop=stop_after_attempt(3),
        retry=retry_if_exception_type(LLMTransientError),
        reraise=True,
    )
    async def chat(
        self,
        transcript: str,
        emotion: str,
        level: int,
        decision: DecisionResult | None = None,
        history: list[Memory] | None = None,
    ) -> LLMResponse:
        """
        Sends the interaction context to OpenRouter and returns a structured response.
        Retries transient errors (5xx / timeouts / connection failures) up to 3 attempts;
        fails fast on 429 rate limits and 4xx client errors.
        """
        try:
            logger.info(
                "llm_request_start model=%s emotion=%s anger_level=%s history_turns=%s",
                self._model_name,
                emotion,
                level,
                len(history or []),
            )

            decision_text = "None"
            if decision:
                decision_text = (
                    f"Warning Level {decision.warning_level}. Action: {decision.punishment_type}."
                )

            total_start = perf_counter()

            # 1. Prompt formatting
            t0 = perf_counter()
            messages = ConversationContextBuilder.build_messages(
                system_prompt=EMOTION_GUARDIAN_SYSTEM_PROMPT,
                history=history or [],
                transcript=transcript,
                emotion=emotion,
                level=level,
                decision_text=decision_text,
            )
            t_format_ms = (perf_counter() - t0) * 1000

            # 2. Provider latency (HTTP + Generation)
            t0 = perf_counter()
            response = await self._llm.ainvoke(messages)
            t_provider_ms = (perf_counter() - t0) * 1000

            # 3. Response parsing & sanitization
            t0 = perf_counter()
            raw_content = response.content if isinstance(response.content, str) else str(response.content)
            response_text = raw_content.replace("*", "").strip()
            token_usage = response.response_metadata.get("token_usage", {}) or {}
            prompt_tokens = token_usage.get("prompt_tokens")
            completion_tokens = token_usage.get("completion_tokens")
            t_parse_ms = (perf_counter() - t0) * 1000

            total_ms = (perf_counter() - total_start) * 1000
            estimated_cost = _estimate_cost_usd(
                prompt_tokens, completion_tokens, self._price_in, self._price_out
            )

            cost_suffix = (
                f" estimated_cost_usd={estimated_cost:.6f}"
                if estimated_cost is not None
                else ""
            )
            logger.info(
                "llm_request_complete model=%s format_ms=%.2f provider_ms=%.2f "
                "parse_ms=%.2f total_ms=%.2f prompt_tokens=%s completion_tokens=%s%s",
                self._model_name,
                t_format_ms,
                t_provider_ms,
                t_parse_ms,
                total_ms,
                prompt_tokens,
                completion_tokens,
                cost_suffix,
            )

            return LLMResponse(
                response=response_text,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                latency_ms=round(total_ms, 2),
                estimated_cost_usd=estimated_cost,
            )

        except (LLMRateLimitError, LLMTransientError, LLMError):
            raise
        except Exception as e:
            status_code = _extract_status_code(e)
            err_str = str(e)
            err_lower = err_str.lower()

            if (
                status_code == 429
                or "429" in err_str
                or "quota" in err_lower
                or "resource exhausted" in err_lower
                or "rate limit" in err_lower
            ):
                logger.error("llm_rate_limit error=%s", e)
                raise LLMRateLimitError("Rate limit exceeded. Please retry later.") from e

            if (
                (status_code is not None and 400 <= status_code < 500)
                or any(code in err_str for code in _NON_RETRYABLE_CLIENT_CODES)
                or "unauthorized" in err_lower
                or "forbidden" in err_lower
            ):
                logger.error("llm_client_error status=%s error=%s", status_code, e)
                raise LLMError(f"Provider error (non-retryable): {e}") from e

            logger.warning("llm_transient_error status=%s error=%s", status_code, e)
            raise LLMTransientError(f"Transient provider failure: {e}") from e

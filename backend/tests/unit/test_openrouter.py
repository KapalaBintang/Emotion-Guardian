"""
Unit tests for OpenRouterService — async invocation, retry on transient errors,
fast-fail on 429/4xx, markdown sanitization, and optional cost calculation.
"""
from unittest.mock import AsyncMock

import httpx
import pytest

from app.llm.exceptions import LLMError, LLMRateLimitError, LLMTransientError
from app.llm.openrouter import OpenRouterService, _estimate_cost_usd
from app.schemas.decision import DecisionResult


def _make_service(mocker, mock_settings):
    """Patches ChatOpenAI so no real network call is made and disables retry sleep."""
    mock_chat_cls = mocker.patch("app.llm.openrouter.ChatOpenAI")
    mock_llm = mocker.MagicMock()
    mock_llm.ainvoke = AsyncMock()
    mock_chat_cls.return_value = mock_llm

    service = OpenRouterService()
    # Disable tenacity sleep in tests so retry tests finish instantly
    service.chat.retry.sleep = AsyncMock()
    return service, mock_chat_cls, mock_llm


class TestOpenRouterService:

    def test_uses_async_httpx_client(self, mocker, mock_settings):
        """ChatOpenAI must receive http_async_client (httpx.AsyncClient), not sync Client."""
        service, mock_chat_cls, _ = _make_service(mocker, mock_settings)
        kwargs = mock_chat_cls.call_args.kwargs
        assert "http_async_client" in kwargs
        assert isinstance(kwargs["http_async_client"], httpx.AsyncClient)
        assert "http_client" not in kwargs

    @pytest.mark.asyncio
    async def test_chat_success_strips_asterisks_and_returns_metadata(self, mocker, mock_settings):
        service, _, mock_llm = _make_service(mocker, mock_settings)

        mock_response = mocker.MagicMock()
        mock_response.content = "  **Calm down** *please*.  "
        mock_response.response_metadata = {
            "token_usage": {"prompt_tokens": 100, "completion_tokens": 25}
        }
        mock_llm.ainvoke.return_value = mock_response

        result = await service.chat("I am furious!", "anger", 4)

        assert result.response == "Calm down please."
        assert result.prompt_tokens == 100
        assert result.completion_tokens == 25
        assert result.latency_ms is not None and result.latency_ms >= 0.0
        assert result.estimated_cost_usd is None  # prices not configured

    @pytest.mark.asyncio
    async def test_chat_estimates_cost_only_when_prices_configured(self, mocker, mock_settings):
        mock_settings.llm_price_per_1k_input = 0.001
        mock_settings.llm_price_per_1k_output = 0.002
        service, _, mock_llm = _make_service(mocker, mock_settings)

        mock_response = mocker.MagicMock()
        mock_response.content = "Take a breath."
        mock_response.response_metadata = {
            "token_usage": {"prompt_tokens": 500, "completion_tokens": 100}
        }
        mock_llm.ainvoke.return_value = mock_response

        result = await service.chat("Ugh", "anger", 3)

        # (500/1000)*0.001 + (100/1000)*0.002 = 0.0005 + 0.0002 = 0.0007
        assert result.estimated_cost_usd == pytest.approx(0.0007)

    @pytest.mark.asyncio
    async def test_chat_missing_token_usage(self, mocker, mock_settings):
        service, _, mock_llm = _make_service(mocker, mock_settings)

        mock_response = mocker.MagicMock()
        mock_response.content = "Stay calm."
        mock_response.response_metadata = {}
        mock_llm.ainvoke.return_value = mock_response

        result = await service.chat("I hate this.", "anger", 3)

        assert result.response == "Stay calm."
        assert result.prompt_tokens is None
        assert result.completion_tokens is None
        assert result.estimated_cost_usd is None

    @pytest.mark.asyncio
    async def test_chat_rate_limit_fails_fast_without_retry(self, mocker, mock_settings):
        service, _, mock_llm = _make_service(mocker, mock_settings)
        mock_llm.ainvoke.side_effect = Exception("429 Resource Exhausted")

        with pytest.raises(LLMRateLimitError):
            await service.chat("I am very angry!", "anger", 4)

        mock_llm.ainvoke.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_chat_quota_exceeded_fails_fast(self, mocker, mock_settings):
        service, _, mock_llm = _make_service(mocker, mock_settings)
        mock_llm.ainvoke.side_effect = Exception("quota exceeded for this project")

        with pytest.raises(LLMRateLimitError):
            await service.chat("I am angry!", "anger", 3)

        mock_llm.ainvoke.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_chat_401_fails_fast_without_retry(self, mocker, mock_settings):
        service, _, mock_llm = _make_service(mocker, mock_settings)
        mock_llm.ainvoke.side_effect = Exception("401 Unauthorized: Invalid API key")

        with pytest.raises(LLMError) as exc_info:
            await service.chat("test", "neutral", 1)

        assert not isinstance(exc_info.value, LLMRateLimitError)
        assert not isinstance(exc_info.value, LLMTransientError)
        mock_llm.ainvoke.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_chat_404_fails_fast_without_retry(self, mocker, mock_settings):
        service, _, mock_llm = _make_service(mocker, mock_settings)
        mock_llm.ainvoke.side_effect = Exception("404 Not Found: model does not exist")

        with pytest.raises(LLMError):
            await service.chat("test", "neutral", 1)

        mock_llm.ainvoke.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_chat_transient_error_retries_and_succeeds(self, mocker, mock_settings):
        """Transient timeout/5xx errors must retry and succeed when provider recovers."""
        service, _, mock_llm = _make_service(mocker, mock_settings)

        ok_response = mocker.MagicMock()
        ok_response.content = "Recovered response."
        ok_response.response_metadata = {}

        mock_llm.ainvoke.side_effect = [
            TimeoutError("Connection timed out"),
            Exception("503 Service Unavailable"),
            ok_response,
        ]

        result = await service.chat("Hello", "neutral", 1)

        assert result.response == "Recovered response."
        assert mock_llm.ainvoke.await_count == 3

    @pytest.mark.asyncio
    async def test_chat_transient_error_exhausts_retries_raises_llm_transient_error(
        self, mocker, mock_settings
    ):
        """After 3 failed transient attempts, raises LLMTransientError (subclass of LLMError)."""
        service, _, mock_llm = _make_service(mocker, mock_settings)
        mock_llm.ainvoke.side_effect = TimeoutError("Connection timeout")

        with pytest.raises(LLMTransientError) as exc_info:
            await service.chat("I am angry!", "anger", 3)

        assert isinstance(exc_info.value, LLMError)
        assert mock_llm.ainvoke.await_count == 3

    @pytest.mark.asyncio
    async def test_decision_context_included_in_messages(self, mocker, mock_settings):
        service, _, mock_llm = _make_service(mocker, mock_settings)
        mock_response = mocker.MagicMock()
        mock_response.content = "Take a breath."
        mock_response.response_metadata = {}
        mock_llm.ainvoke.return_value = mock_response

        decision = DecisionResult(
            warning_level=2,
            punishment_type="warning_message",
            reward_type="none",
            system_action="proceed_to_llm",
            reasoning="Level 4",
        )
        await service.chat("transcript text", "anger", 4, decision=decision)

        messages = mock_llm.ainvoke.call_args.args[0]
        assert "Warning Level 2" in messages[-1].content
        assert "warning_message" in messages[-1].content


def test_estimate_cost_usd_returns_none_when_incomplete():
    assert _estimate_cost_usd(100, 50, None, 0.002) is None
    assert _estimate_cost_usd(100, 50, 0.001, None) is None
    assert _estimate_cost_usd(None, 50, 0.001, 0.002) is None

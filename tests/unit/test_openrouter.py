"""
Unit tests for OpenRouterService — success, rate limit, 4xx, and generic error branches.
"""
import pytest

from app.llm.exceptions import LLMError, LLMRateLimitError


def _make_service(mocker, mock_settings):
    """Helper: patches ChatOpenAI so no real HTTP call is made."""
    mocker.patch("app.llm.openrouter.ChatOpenAI")
    from app.llm.openrouter import OpenRouterService
    return OpenRouterService()


class TestOpenRouterService:

    def test_chat_success_returns_llm_response(self, mocker, mock_settings):
        service = _make_service(mocker, mock_settings)

        mock_chain = mocker.MagicMock()
        mock_response = mocker.MagicMock()
        mock_response.content = "  Calm down.  "
        mock_response.response_metadata = {
            "token_usage": {"prompt_tokens": 10, "completion_tokens": 5}
        }
        mock_chain.invoke.return_value = mock_response
        service._chain = mock_chain

        result = service.chat("I am furious!", "anger", 4)

        assert result.response == "Calm down."  # stripped
        assert result.prompt_tokens == 10
        assert result.completion_tokens == 5

    def test_chat_missing_token_usage(self, mocker, mock_settings):
        """If token_usage is absent, tokens should be None — no crash."""
        service = _make_service(mocker, mock_settings)

        mock_chain = mocker.MagicMock()
        mock_response = mocker.MagicMock()
        mock_response.content = "Stay calm."
        mock_response.response_metadata = {}
        mock_chain.invoke.return_value = mock_response
        service._chain = mock_chain

        result = service.chat("I hate this.", "anger", 3)

        assert result.response == "Stay calm."
        assert result.prompt_tokens is None
        assert result.completion_tokens is None

    def test_chat_rate_limit_raises_immediately(self, mocker, mock_settings):
        """HTTP 429 errors must raise LLMRateLimitError without retrying."""
        service = _make_service(mocker, mock_settings)

        mock_chain = mocker.MagicMock()
        mock_chain.invoke.side_effect = Exception("429 Resource Exhausted")
        service._chain = mock_chain

        with pytest.raises(LLMRateLimitError):
            service.chat("I am very angry!", "anger", 4)

        mock_chain.invoke.assert_called_once()  # No retry

    def test_chat_quota_exceeded_raises_rate_limit(self, mocker, mock_settings):
        """'quota' keyword in error message should also trigger LLMRateLimitError."""
        service = _make_service(mocker, mock_settings)

        mock_chain = mocker.MagicMock()
        mock_chain.invoke.side_effect = Exception("quota exceeded for this project")
        service._chain = mock_chain

        with pytest.raises(LLMRateLimitError):
            service.chat("I am angry!", "anger", 3)

    def test_chat_401_raises_llm_error_not_rate_limit(self, mocker, mock_settings):
        """HTTP 401 Unauthorized must raise LLMError (not LLMRateLimitError) and not retry."""
        service = _make_service(mocker, mock_settings)

        mock_chain = mocker.MagicMock()
        mock_chain.invoke.side_effect = Exception("401 Unauthorized: Invalid API key")
        service._chain = mock_chain

        with pytest.raises(LLMError) as exc_info:
            service.chat("test", "neutral", 1)

        assert not isinstance(exc_info.value, LLMRateLimitError)
        mock_chain.invoke.assert_called_once()  # No retry on 401

    def test_chat_404_raises_llm_error_not_retried(self, mocker, mock_settings):
        """HTTP 404 (model not found) must raise LLMError immediately."""
        service = _make_service(mocker, mock_settings)

        mock_chain = mocker.MagicMock()
        mock_chain.invoke.side_effect = Exception("404 Not Found: model does not exist")
        service._chain = mock_chain

        with pytest.raises(LLMError):
            service.chat("test", "neutral", 1)

        mock_chain.invoke.assert_called_once()

    def test_chat_generic_error_raises_llm_error(self, mocker, mock_settings):
        """Non-rate-limit errors must raise the generic LLMError."""
        service = _make_service(mocker, mock_settings)

        mock_chain = mocker.MagicMock()
        mock_chain.invoke.side_effect = Exception("Connection timeout")
        service._chain = mock_chain

        with pytest.raises(LLMError) as exc_info:
            service.chat("I am angry!", "anger", 3)

        assert not isinstance(exc_info.value, LLMRateLimitError)

    def test_chain_receives_correct_inputs(self, mocker, mock_settings):
        """Verify the chain is invoked with the exact expected payload."""
        service = _make_service(mocker, mock_settings)

        mock_chain = mocker.MagicMock()
        mock_response = mocker.MagicMock()
        mock_response.content = "Take a breath."
        mock_response.response_metadata = {}
        mock_chain.invoke.return_value = mock_response
        service._chain = mock_chain

        service.chat("transcript text", "neutral", 2)

        mock_chain.invoke.assert_called_once_with({
            "transcript": "transcript text",
            "emotion": "neutral",
            "level": 2,
            "decision": "None"
        })

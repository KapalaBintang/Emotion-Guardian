import pytest

from app.llm.exceptions import LLMError, LLMRateLimitError


def test_gemini_service_success(mocker):
    mocker.patch("app.core.config.get_settings", return_value=mocker.MagicMock(
        google_api_key="fake_key",
        gemini_model="gemini-2.5-flash",
        gemini_temperature=0.7,
        gemini_max_tokens=100,
    ))
    mocker.patch("app.llm.gemini.ChatGoogleGenerativeAI")

    from app.llm.gemini import GeminiService
    service = GeminiService()

    mock_response = mocker.MagicMock()
    mock_response.content = "Calm down, take a deep breath."
    mock_response.response_metadata = {
        "token_usage": {"prompt_tokens": 10, "completion_tokens": 5}
    }

    mock_chain = mocker.MagicMock()
    mock_chain.invoke.return_value = mock_response
    service._chain = mock_chain

    result = service.chat("I am very angry!", "anger", 4)

    assert result.response == "Calm down, take a deep breath."
    assert result.prompt_tokens == 10
    assert result.completion_tokens == 5
    mock_chain.invoke.assert_called_once()


def test_gemini_service_rate_limit_raises_immediately(mocker):
    """Rate limit errors must NOT be retried — they should fail immediately."""
    mocker.patch("app.core.config.get_settings", return_value=mocker.MagicMock(
        google_api_key="fake_key",
        gemini_model="gemini-2.5-flash",
        gemini_temperature=0.7,
        gemini_max_tokens=100,
    ))
    mocker.patch("app.llm.gemini.ChatGoogleGenerativeAI")

    from app.llm.gemini import GeminiService
    service = GeminiService()

    mock_chain = mocker.MagicMock()
    mock_chain.invoke.side_effect = Exception("429 Resource Exhausted")
    service._chain = mock_chain

    with pytest.raises(LLMRateLimitError):
        service.chat("I am very angry!", "anger", 4)

    # Must not be retried — only called once
    mock_chain.invoke.assert_called_once()

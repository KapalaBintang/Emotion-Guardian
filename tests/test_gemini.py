import pytest
from app.llm.gemini import GeminiService
from app.llm.exceptions import LLMRateLimitError, LLMError

def test_gemini_service_success(mocker):
    mocker.patch('os.getenv', return_value="fake_api_key")
    
    mock_llm_instance = mocker.MagicMock()
    mock_llm_class = mocker.patch('app.llm.gemini.ChatGoogleGenerativeAI', return_value=mock_llm_instance)
    
    service = GeminiService()
    
    mock_response = mocker.MagicMock()
    mock_response.content = "Calm down, take a deep breath."
    mock_response.response_metadata = {
        'token_usage': {
            'prompt_tokens': 10,
            'completion_tokens': 5
        }
    }
    
    mock_chain = mocker.MagicMock()
    mock_chain.invoke.return_value = mock_response
    service.chain = mock_chain
    
    result = service.chat("I am very angry!", "anger", 4)
    
    assert result.response == "Calm down, take a deep breath."
    assert result.prompt_tokens == 10
    assert result.completion_tokens == 5
    mock_chain.invoke.assert_called_once()

def test_gemini_service_rate_limit(mocker):
    mocker.patch('os.getenv', return_value="fake_api_key")
    mocker.patch('app.llm.gemini.ChatGoogleGenerativeAI')
    
    service = GeminiService()
    
    mock_chain = mocker.MagicMock()
    mock_chain.invoke.side_effect = Exception("429 Resource Exhausted")
    service.chain = mock_chain
    
    with pytest.raises(LLMRateLimitError):
        service.chat("I am very angry!", "anger", 4)

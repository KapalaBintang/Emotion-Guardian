import pytest
from app.audio.whisper import WhisperService
from app.audio.exceptions import WhisperError

def test_whisper_lazy_load_and_success(mocker):
    # Mock WhisperModel
    mock_model_class = mocker.patch('app.audio.whisper.WhisperModel')
    mock_model_instance = mock_model_class.return_value
    
    # Mock the return value of transcribe
    mock_info = mocker.MagicMock()
    mock_info.language = "en"
    
    mock_segment = mocker.MagicMock()
    mock_segment.text = "Hello world"
    
    mock_model_instance.transcribe.return_value = ([mock_segment], mock_info)
    
    service = WhisperService()
    
    # Verify model is NOT loaded on init
    assert service.model is None
    mock_model_class.assert_not_called()
    
    # Transcribe
    result = service.transcribe("dummy.wav")
    
    # Verify model WAS loaded during transcribe
    mock_model_class.assert_called_once_with("base", device="auto", compute_type="default")
    assert service.model is not None
    
    # Verify result
    assert result.text == "Hello world"
    assert result.language == "en"
    assert result.processing_time >= 0

def test_whisper_load_failure(mocker):
    mocker.patch('app.audio.whisper.WhisperModel', side_effect=Exception("Load fail"))
    
    service = WhisperService()
    with pytest.raises(WhisperError):
        service.transcribe("dummy.wav")

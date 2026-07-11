import pytest

from app.audio.exceptions import WhisperError
from app.audio.whisper import WhisperService


def test_whisper_lazy_load_and_success(mocker):
    mocker.patch("app.core.config.get_settings", return_value=mocker.MagicMock(
        whisper_model="base",
        whisper_device="auto",
        whisper_compute_type="default",
    ))
    mock_model_class = mocker.patch("app.audio.whisper.WhisperModel")
    mock_model_instance = mock_model_class.return_value

    mock_info = mocker.MagicMock()
    mock_info.language = "en"

    mock_segment = mocker.MagicMock()
    mock_segment.text = "Hello world"

    mock_model_instance.transcribe.return_value = ([mock_segment], mock_info)

    service = WhisperService()

    # Model should NOT be loaded on init
    assert service._model is None
    mock_model_class.assert_not_called()

    result = service.transcribe("dummy.wav")

    # Model should be loaded after first transcribe
    mock_model_class.assert_called_once_with("base", device="auto", compute_type="default")
    assert service._model is not None
    assert result.text == "Hello world"
    assert result.language == "en"
    assert result.processing_time >= 0


def test_whisper_load_failure(mocker):
    mocker.patch("app.core.config.get_settings", return_value=mocker.MagicMock(
        whisper_model="base",
        whisper_device="auto",
        whisper_compute_type="default",
    ))
    mocker.patch("app.audio.whisper.WhisperModel", side_effect=Exception("Load fail"))

    service = WhisperService()
    with pytest.raises(WhisperError):
        service.transcribe("dummy.wav")

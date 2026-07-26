"""
Unit tests for WhisperService.
"""
import pytest

from app.audio.exceptions import WhisperError
from app.audio.whisper import WhisperService


class TestWhisperService:

    def test_model_is_not_loaded_on_init(self, mocker, mock_settings):
        mock_cls = mocker.patch("app.audio.whisper.WhisperModel")
        service = WhisperService()

        assert service._model is None
        mock_cls.assert_not_called()

    def test_transcribe_lazy_loads_model(self, mocker, mock_settings):
        mock_cls = mocker.patch("app.audio.whisper.WhisperModel")
        mock_instance = mock_cls.return_value
        mock_info = mocker.MagicMock(language="en")
        mock_seg = mocker.MagicMock(text="Hello world")
        mock_instance.transcribe.return_value = ([mock_seg], mock_info)

        service = WhisperService()
        service.transcribe("dummy.wav")

        mock_cls.assert_called_once_with("base", device="auto", compute_type="default")
        assert service._model is not None

    def test_transcribe_returns_correct_result(self, mocker, mock_settings):
        mock_cls = mocker.patch("app.audio.whisper.WhisperModel")
        mock_instance = mock_cls.return_value
        mock_info = mocker.MagicMock(language="id")
        mock_seg = mocker.MagicMock(text="Saya sangat marah")
        mock_instance.transcribe.return_value = ([mock_seg], mock_info)

        service = WhisperService()
        result = service.transcribe("dummy.wav")

        assert result.text == "Saya sangat marah"
        assert result.language == "id"
        assert result.processing_time >= 0.0

    def test_transcribe_joins_multiple_segments(self, mocker, mock_settings):
        mock_cls = mocker.patch("app.audio.whisper.WhisperModel")
        mock_instance = mock_cls.return_value
        mock_info = mocker.MagicMock(language="en")
        segs = [mocker.MagicMock(text="Hello"), mocker.MagicMock(text="world")]
        mock_instance.transcribe.return_value = (segs, mock_info)

        service = WhisperService()
        result = service.transcribe("dummy.wav")

        assert result.text == "Hello world"

    def test_transcribe_model_load_failure(self, mocker, mock_settings):
        mocker.patch("app.audio.whisper.WhisperModel", side_effect=Exception("OOM"))

        service = WhisperService()
        with pytest.raises(WhisperError, match="Failed to load Whisper model"):
            service.transcribe("dummy.wav")

    def test_transcribe_inference_failure(self, mocker, mock_settings):
        mock_cls = mocker.patch("app.audio.whisper.WhisperModel")
        mock_instance = mock_cls.return_value
        mock_instance.transcribe.side_effect = RuntimeError("CUDA error")

        service = WhisperService()
        with pytest.raises(WhisperError, match="Transcription failed"):
            service.transcribe("dummy.wav")

    def test_model_cached_after_first_load(self, mocker, mock_settings):
        """Model should only be loaded once across multiple transcribe() calls."""
        mock_cls = mocker.patch("app.audio.whisper.WhisperModel")
        mock_instance = mock_cls.return_value
        mock_info = mocker.MagicMock(language="en")
        mock_instance.transcribe.return_value = ([mocker.MagicMock(text="hi")], mock_info)

        service = WhisperService()
        service.transcribe("a.wav")
        service.transcribe("b.wav")

        mock_cls.assert_called_once()  # Only instantiated once

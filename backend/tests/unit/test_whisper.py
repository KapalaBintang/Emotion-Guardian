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

    def test_transcribe_lazy_loads_model_with_configured_settings(
        self, mocker, mock_settings, real_wav_file
    ):
        mock_cls = mocker.patch("app.audio.whisper.WhisperModel")
        mock_instance = mock_cls.return_value
        mock_info = mocker.MagicMock(language="en")
        mock_seg = mocker.MagicMock(text="Hello world")
        mock_instance.transcribe.return_value = ([mock_seg], mock_info)

        service = WhisperService()
        service.transcribe(real_wav_file)

        mock_cls.assert_called_once_with(
            "base",
            device="auto",
            compute_type="default",
            cpu_threads=4,
            num_workers=2,
        )
        assert service._model is not None

    def test_transcribe_passes_configured_language(self, mocker, mock_settings, real_wav_file):
        mock_settings.whisper_language = "id"
        mock_cls = mocker.patch("app.audio.whisper.WhisperModel")
        mock_instance = mock_cls.return_value
        mock_info = mocker.MagicMock(language="id")
        mock_seg = mocker.MagicMock(text="Saya sangat marah")
        mock_instance.transcribe.return_value = ([mock_seg], mock_info)

        service = WhisperService()
        result = service.transcribe(real_wav_file)

        assert result.text == "Saya sangat marah"
        assert result.language == "id"
        assert mock_instance.transcribe.call_args.kwargs["language"] == "id"

    def test_transcribe_joins_multiple_segments(self, mocker, mock_settings, real_wav_file):
        mock_cls = mocker.patch("app.audio.whisper.WhisperModel")
        mock_instance = mock_cls.return_value
        mock_info = mocker.MagicMock(language="en")
        segs = [mocker.MagicMock(text="Hello"), mocker.MagicMock(text="world")]
        mock_instance.transcribe.return_value = (segs, mock_info)

        service = WhisperService()
        result = service.transcribe(real_wav_file)

        assert result.text == "Hello world"

    def test_transcribe_model_load_failure(self, mocker, mock_settings, real_wav_file):
        mocker.patch("app.audio.whisper.WhisperModel", side_effect=Exception("OOM"))

        service = WhisperService()
        with pytest.raises(WhisperError, match="Failed to load Whisper model"):
            service.transcribe(real_wav_file)

    def test_transcribe_inference_failure(self, mocker, mock_settings, real_wav_file):
        mock_cls = mocker.patch("app.audio.whisper.WhisperModel")
        mock_instance = mock_cls.return_value
        mock_instance.transcribe.side_effect = RuntimeError("CUDA error")

        service = WhisperService()
        with pytest.raises(WhisperError, match="Transcription failed"):
            service.transcribe(real_wav_file)

    def test_model_cached_after_first_load(self, mocker, mock_settings, real_wav_file):
        mock_cls = mocker.patch("app.audio.whisper.WhisperModel")
        mock_instance = mock_cls.return_value
        mock_info = mocker.MagicMock(language="en")
        mock_instance.transcribe.return_value = ([mocker.MagicMock(text="hi")], mock_info)

        service = WhisperService()
        service.transcribe(real_wav_file)
        service.transcribe(real_wav_file)

        mock_cls.assert_called_once()

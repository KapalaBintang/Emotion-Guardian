"""
Unit tests for AIService — all pipeline branches including the empty-transcript path.
"""
import pytest

from app.schemas.pipeline import PipelineResult
from app.services.ai import AIService


def _make_service(mocker, tmp_path, speech=True, transcript_text="I am furious"):
    """Helper that constructs a fully-mocked AIService."""
    audio_file = tmp_path / "test.wav"
    audio_file.write_bytes(b"")

    recorder = mocker.MagicMock()
    recorder.record.return_value = audio_file

    vad = mocker.MagicMock()
    vad.detect.return_value = {"speech_detected": speech, "segments": []}

    whisper = mocker.MagicMock()
    mock_transcript = mocker.MagicMock()
    mock_transcript.text = transcript_text
    whisper.transcribe.return_value = mock_transcript

    emotion = mocker.MagicMock()
    mock_emotion = mocker.MagicMock()
    mock_emotion.emotion = "anger"
    mock_emotion.level = 4
    emotion.analyze.return_value = mock_emotion

    gemini = mocker.MagicMock()
    mock_llm = mocker.MagicMock()
    mock_llm.response = "Please calm down."
    gemini.chat.return_value = mock_llm

    service = AIService(recorder, vad, whisper, emotion, gemini)
    return service, audio_file, recorder, vad, whisper, emotion, gemini


class TestAIService:

    def test_full_pipeline_returns_pipeline_result(self, mocker, tmp_path):
        service, audio_file, *_ = _make_service(mocker, tmp_path)
        result = service.process_interaction(duration=2, temp_audio_path=str(audio_file))

        assert isinstance(result, PipelineResult)
        assert result.speech_detected is True
        assert result.transcript == "I am furious"
        assert result.emotion == "anger"
        assert result.anger_level == 4
        assert result.ai_response == "Please calm down."
        assert result.processing_time >= 0.0

    def test_no_speech_short_circuits(self, mocker, tmp_path):
        """When VAD returns no speech, Whisper and Gemini must never be called."""
        service, audio_file, _, _, whisper, emotion, gemini = _make_service(
            mocker, tmp_path, speech=False
        )
        result = service.process_interaction(duration=1, temp_audio_path=str(audio_file))

        assert result.speech_detected is False
        assert result.transcript is None
        assert result.ai_response is None
        whisper.transcribe.assert_not_called()
        emotion.analyze.assert_not_called()
        gemini.chat.assert_not_called()

    def test_empty_transcript_short_circuits(self, mocker, tmp_path):
        """When Whisper returns an empty string, Emotion and Gemini must not be called."""
        service, audio_file, _, _, _, emotion, gemini = _make_service(
            mocker, tmp_path, speech=True, transcript_text=""
        )
        result = service.process_interaction(duration=1, temp_audio_path=str(audio_file))

        assert result.speech_detected is True
        assert result.transcript == ""
        assert result.emotion is None
        assert result.ai_response is None
        emotion.analyze.assert_not_called()
        gemini.chat.assert_not_called()

    def test_temp_file_deleted_on_success(self, mocker, tmp_path):
        service, audio_file, *_ = _make_service(mocker, tmp_path)
        service.process_interaction(duration=2, temp_audio_path=str(audio_file))

        assert not audio_file.exists()

    def test_temp_file_deleted_on_exception(self, mocker, tmp_path):
        """The temp file must be removed even when the pipeline raises."""
        audio_file = tmp_path / "test.wav"
        audio_file.write_bytes(b"")

        recorder = mocker.MagicMock()
        recorder.record.return_value = audio_file

        vad = mocker.MagicMock()
        vad.detect.side_effect = RuntimeError("VAD crashed")

        service = AIService(
            recorder, vad,
            mocker.MagicMock(), mocker.MagicMock(), mocker.MagicMock()
        )

        with pytest.raises(RuntimeError):
            service.process_interaction(duration=1, temp_audio_path=str(audio_file))

        assert not audio_file.exists()

    def test_temp_file_deleted_on_no_speech(self, mocker, tmp_path):
        """The temp file must be removed on early-exit (no speech)."""
        service, audio_file, *_ = _make_service(mocker, tmp_path, speech=False)
        service.process_interaction(duration=1, temp_audio_path=str(audio_file))

        assert not audio_file.exists()

    def test_correct_arguments_passed_to_services(self, mocker, tmp_path):
        """Verify exact arguments flowing between orchestrator and each service."""
        service, audio_file, _, _, whisper, emotion, gemini = _make_service(mocker, tmp_path)
        service.process_interaction(duration=3, temp_audio_path=str(audio_file))

        whisper.transcribe.assert_called_once_with(audio_file)
        emotion.analyze.assert_called_once_with(
            audio_path=audio_file, transcript="I am furious", duration=3.0
        )
        gemini.chat.assert_called_once_with(
            transcript="I am furious", emotion="anger", level=4
        )

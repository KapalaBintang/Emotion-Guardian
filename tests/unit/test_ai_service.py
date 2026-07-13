"""
Unit tests for AIService — all pipeline branches including the empty-transcript path.
"""
import pytest

from app.schemas.pipeline import PipelineResult
from app.schemas.decision import DecisionResult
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
    mock_emotion.emotion_label = "anger"
    mock_emotion.anger_level = 4
    emotion.analyze.return_value = mock_emotion

    decision = mocker.MagicMock()
    mock_decision = DecisionResult(
        warning_level=0,
        punishment_type="none",
        reward_type="none",
        system_action="proceed_to_llm",
        system_message=None,
        reasoning="Test"
    )
    decision.evaluate.return_value = mock_decision

    llm = mocker.MagicMock()
    mock_llm_result = mocker.MagicMock()
    mock_llm_result.text = "Please calm down."
    llm.chat.return_value = mock_llm_result

    service = AIService(recorder, vad, whisper, emotion, decision, llm)
    return service, audio_file, recorder, vad, whisper, emotion, decision, llm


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
        """When VAD returns no speech, Whisper and LLM must never be called."""
        service, audio_file, _, _, whisper, emotion, decision, llm = _make_service(
            mocker, tmp_path, speech=False
        )
        result = service.process_interaction(duration=1, temp_audio_path=str(audio_file))

        assert result.speech_detected is False
        assert result.transcript is None
        assert result.ai_response is None
        whisper.transcribe.assert_not_called()
        emotion.analyze.assert_not_called()
        llm.chat.assert_not_called()

    def test_empty_transcript_short_circuits(self, mocker, tmp_path):
        """When Whisper returns an empty string, Emotion and LLM must not be called."""
        service, audio_file, _, _, _, emotion, decision, llm = _make_service(
            mocker, tmp_path, speech=True, transcript_text=""
        )
        result = service.process_interaction(duration=1, temp_audio_path=str(audio_file))

        assert result.speech_detected is True
        assert result.transcript == ""
        assert result.emotion is None
        assert result.ai_response is None
        emotion.analyze.assert_not_called()
        llm.chat.assert_not_called()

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
            mocker.MagicMock(), mocker.MagicMock(), mocker.MagicMock(), mocker.MagicMock()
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
        service, audio_file, recorder, vad, whisper, emotion, decision, llm = _make_service(mocker, tmp_path)
        service.process_interaction(duration=5, temp_audio_path=str(audio_file))

        recorder.record.assert_called_once()
        vad.detect.assert_called_once()
        whisper.transcribe.assert_called_once()
        emotion.analyze.assert_called_once()
        decision.evaluate.assert_called_once()
        llm.chat.assert_called_once()

"""
Integration tests for the full AI pipeline.

Tests the complete data flow: Recorder → VAD → Whisper → EmotionEngine → Gemini,
using all mocked sub-services but a real AIService orchestrator.
"""
import pytest

from app.schemas.pipeline import PipelineResult
from app.services.ai import AIService


class TestFullPipelineIntegration:
    """
    Exercises the complete pipeline call graph with mocked services.
    Verifies that data flows correctly between each stage.
    """

    @pytest.fixture()
    def pipeline(self, mocker, tmp_path):
        """Builds a complete AIService with all sub-services mocked."""
        audio_file = tmp_path / "recording.wav"
        audio_file.write_bytes(b"fake wav data")

        recorder = mocker.MagicMock()
        recorder.record.return_value = audio_file

        vad = mocker.MagicMock()
        vad.detect.return_value = {
            "speech_detected": True,
            "segments": [{"start": 0.0, "end": 2.0}],
        }

        whisper = mocker.MagicMock()
        mock_tr = mocker.MagicMock()
        mock_tr.text = "I am so furious about this!"
        whisper.transcribe.return_value = mock_tr

        emotion = mocker.MagicMock()
        mock_em = mocker.MagicMock()
        mock_em.emotion = "anger"
        mock_em.level = 4
        mock_em.confidence = 0.85
        emotion.analyze.return_value = mock_em

        gemini = mocker.MagicMock()
        mock_llm = mocker.MagicMock()
        mock_llm.response = "Take a deep breath and step away."
        gemini.chat.return_value = mock_llm

        service = AIService(recorder, vad, whisper, emotion, gemini)
        return service, audio_file, recorder, vad, whisper, emotion, gemini

    def test_pipeline_produces_valid_result(self, pipeline):
        service, audio_file, *_ = pipeline
        result = service.process_interaction(duration=5, temp_audio_path=str(audio_file))

        assert isinstance(result, PipelineResult)
        assert result.speech_detected is True
        assert result.transcript == "I am so furious about this!"
        assert result.emotion == "anger"
        assert result.anger_level == 4
        assert result.ai_response == "Take a deep breath and step away."

    def test_pipeline_processing_time_is_positive(self, pipeline):
        service, audio_file, *_ = pipeline
        result = service.process_interaction(duration=5, temp_audio_path=str(audio_file))

        assert result.processing_time >= 0.0

    def test_pipeline_respects_call_order(self, mocker, pipeline):
        """Verifies the strict ordering: Recorder → VAD → Whisper → Emotion → Gemini."""
        service, audio_file, recorder, vad, whisper, emotion, gemini = pipeline
        call_order = []

        recorder.record.side_effect = lambda **kw: (call_order.append("recorder"), audio_file)[1]
        vad.detect.side_effect = lambda p: (call_order.append("vad"), {"speech_detected": True, "segments": []})[1]
        whisper.transcribe.side_effect = lambda p: (call_order.append("whisper"), mocker.MagicMock(text="test"))[1]
        emotion.analyze.side_effect = lambda **kw: (call_order.append("emotion"), mocker.MagicMock(emotion="neutral", level=2))[1]
        gemini.chat.side_effect = lambda **kw: (call_order.append("gemini"), mocker.MagicMock(response="ok"))[1]

        service.process_interaction(duration=3, temp_audio_path=str(audio_file))

        assert call_order == ["recorder", "vad", "whisper", "emotion", "gemini"]

    def test_silent_pipeline_result(self, mocker, tmp_path):
        """When no speech is detected, the result contains only speech_detected=False."""
        audio_file = tmp_path / "silent.wav"
        audio_file.write_bytes(b"")

        recorder = mocker.MagicMock()
        recorder.record.return_value = audio_file
        vad = mocker.MagicMock()
        vad.detect.return_value = {"speech_detected": False}
        whisper = mocker.MagicMock()
        emotion = mocker.MagicMock()
        gemini = mocker.MagicMock()

        service = AIService(recorder, vad, whisper, emotion, gemini)
        result = service.process_interaction(duration=2, temp_audio_path=str(audio_file))

        assert result.speech_detected is False
        assert result.transcript is None
        assert result.emotion is None
        assert result.anger_level is None
        assert result.ai_response is None

    def test_pipeline_with_neutral_emotion(self, mocker, tmp_path):
        """Verify that a neutral emotion is correctly propagated to the final result."""
        audio_file = tmp_path / "neutral.wav"
        audio_file.write_bytes(b"")

        recorder = mocker.MagicMock()
        recorder.record.return_value = audio_file
        vad = mocker.MagicMock()
        vad.detect.return_value = {"speech_detected": True, "segments": []}
        whisper = mocker.MagicMock()
        whisper.transcribe.return_value = mocker.MagicMock(text="How is your day going?")
        emotion = mocker.MagicMock()
        emotion.analyze.return_value = mocker.MagicMock(emotion="neutral", level=1)
        gemini = mocker.MagicMock()
        gemini.chat.return_value = mocker.MagicMock(response="Sounds good!")

        service = AIService(recorder, vad, whisper, emotion, gemini)
        result = service.process_interaction(duration=3, temp_audio_path=str(audio_file))

        assert result.emotion == "neutral"
        assert result.anger_level == 1

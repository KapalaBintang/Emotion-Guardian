import pytest

from app.schemas.pipeline import PipelineResult
from app.services.ai import AIService


def test_ai_service_no_speech(mocker, tmp_path):
    recorder = mocker.MagicMock()
    audio_file = tmp_path / "test.wav"
    audio_file.write_bytes(b"")
    recorder.record.return_value = audio_file

    vad = mocker.MagicMock()
    vad.detect.return_value = {"speech_detected": False}

    whisper = mocker.MagicMock()
    emotion_engine = mocker.MagicMock()
    gemini = mocker.MagicMock()

    service = AIService(recorder, vad, whisper, emotion_engine, gemini)
    result = service.process_interaction(duration=1, temp_audio_path=str(audio_file))

    assert result.speech_detected is False
    assert result.transcript is None
    whisper.transcribe.assert_not_called()
    emotion_engine.analyze.assert_not_called()
    gemini.chat.assert_not_called()


def test_ai_service_full_pipeline(mocker, tmp_path):
    audio_file = tmp_path / "test.wav"
    audio_file.write_bytes(b"")

    recorder = mocker.MagicMock()
    recorder.record.return_value = audio_file

    vad = mocker.MagicMock()
    vad.detect.return_value = {"speech_detected": True, "segments": [{"start": 0, "end": 1}]}

    whisper = mocker.MagicMock()
    mock_transcript = mocker.MagicMock()
    mock_transcript.text = "I am furious"
    whisper.transcribe.return_value = mock_transcript

    emotion_engine = mocker.MagicMock()
    mock_emotion = mocker.MagicMock()
    mock_emotion.emotion = "anger"
    mock_emotion.level = 4
    emotion_engine.analyze.return_value = mock_emotion

    gemini = mocker.MagicMock()
    mock_llm = mocker.MagicMock()
    mock_llm.response = "Please calm down."
    gemini.chat.return_value = mock_llm

    service = AIService(recorder, vad, whisper, emotion_engine, gemini)
    result = service.process_interaction(duration=2, temp_audio_path=str(audio_file))

    assert result.speech_detected is True
    assert result.transcript == "I am furious"
    assert result.emotion == "anger"
    assert result.anger_level == 4
    assert result.ai_response == "Please calm down."
    assert result.processing_time >= 0

    whisper.transcribe.assert_called_once_with(audio_file)
    emotion_engine.analyze.assert_called_once_with(
        audio_path=audio_file, transcript="I am furious", duration=2.0
    )
    gemini.chat.assert_called_once_with(transcript="I am furious", emotion="anger", level=4)


def test_ai_service_cleans_up_on_error(mocker, tmp_path):
    """Temp file must be deleted even when the pipeline raises an exception."""
    audio_file = tmp_path / "test.wav"
    audio_file.write_bytes(b"")

    recorder = mocker.MagicMock()
    recorder.record.return_value = audio_file

    vad = mocker.MagicMock()
    vad.detect.side_effect = RuntimeError("VAD crashed")

    service = AIService(recorder, vad, mocker.MagicMock(), mocker.MagicMock(), mocker.MagicMock())

    with pytest.raises(RuntimeError):
        service.process_interaction(duration=1, temp_audio_path=str(audio_file))

    assert not audio_file.exists(), "Temp file should be deleted after exception"

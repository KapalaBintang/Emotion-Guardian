import pytest
from app.services.ai import AIService
from app.schemas.pipeline import PipelineResult

def test_ai_service_no_speech(mocker):
    recorder = mocker.MagicMock()
    recorder.record.return_value = "dummy.wav"
    
    vad = mocker.MagicMock()
    vad.detect.return_value = {"speech_detected": False}
    
    whisper = mocker.MagicMock()
    emotion_engine = mocker.MagicMock()
    gemini = mocker.MagicMock()
    
    service = AIService(recorder, vad, whisper, emotion_engine, gemini)
    
    result = service.process_interaction(duration=1)
    
    assert result.speech_detected is False
    assert result.transcript is None
    whisper.transcribe.assert_not_called()
    emotion_engine.analyze.assert_not_called()
    gemini.chat.assert_not_called()

def test_ai_service_full_pipeline(mocker):
    # Mocking os.path.exists and os.remove
    mocker.patch('os.path.exists', return_value=True)
    mocker.patch('os.remove')

    recorder = mocker.MagicMock()
    recorder.record.return_value = "dummy.wav"
    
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
    mock_llm_response = mocker.MagicMock()
    mock_llm_response.response = "Please calm down."
    gemini.chat.return_value = mock_llm_response
    
    service = AIService(recorder, vad, whisper, emotion_engine, gemini)
    
    result = service.process_interaction(duration=2)
    
    assert result.speech_detected is True
    assert result.transcript == "I am furious"
    assert result.emotion == "anger"
    assert result.anger_level == 4
    assert result.ai_response == "Please calm down."
    assert result.processing_time >= 0
    
    whisper.transcribe.assert_called_once_with("dummy.wav")
    emotion_engine.analyze.assert_called_once_with(audio_path="dummy.wav", transcript="I am furious", duration=2.0)
    gemini.chat.assert_called_once_with(transcript="I am furious", emotion="anger", level=4)

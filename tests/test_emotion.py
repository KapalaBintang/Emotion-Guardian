import numpy as np
import pytest

from app.emotion.engine import HeuristicEmotionEngine


def test_emotion_neutral(mocker):
    mocker.patch("soundfile.read", return_value=(np.zeros(16000), 16000))

    engine = HeuristicEmotionEngine()
    result = engine.analyze(
        audio_path="dummy.wav",
        transcript="Hello, how are you today?",
        duration=3.0,
    )

    assert result.emotion == "neutral"
    assert result.level < 3


def test_emotion_angry(mocker):
    # High RMS amplitude → high volume score
    mocker.patch("soundfile.read", return_value=(np.ones(16000) * 0.3, 16000))

    engine = HeuristicEmotionEngine()
    result = engine.analyze(
        audio_path="dummy.wav",
        transcript="I am so ANGRY and furious right now!",
        duration=2.0,
    )

    assert result.emotion == "anger"
    assert result.level >= 3


def test_emotion_short_clip_low_confidence(mocker):
    mocker.patch("soundfile.read", return_value=(np.zeros(16000), 16000))

    engine = HeuristicEmotionEngine()
    result = engine.analyze(
        audio_path="dummy.wav",
        transcript="Hi",
        duration=0.5,
    )

    assert result.confidence < 0.5

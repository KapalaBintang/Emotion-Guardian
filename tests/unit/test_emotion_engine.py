"""
Comprehensive unit tests for HeuristicEmotionEngine covering all branches.
"""
import numpy as np
import pytest

from app.emotion.engine import HeuristicEmotionEngine


# ── Volume Analysis ───────────────────────────────────────────────────────────

def test_volume_mono_silent_audio(mocker):
    """Zero-amplitude mono audio → volume score of 0."""
    mocker.patch("soundfile.read", return_value=(np.zeros(16000, dtype=np.float32), 16000))
    engine = HeuristicEmotionEngine()
    score = engine._analyze_volume("dummy.wav")
    assert score == 0.0


def test_volume_mono_loud_audio(mocker):
    """High-amplitude mono audio → volume score capped at 1.0."""
    mocker.patch("soundfile.read", return_value=(np.ones(16000, dtype=np.float32) * 0.5, 16000))
    engine = HeuristicEmotionEngine()
    score = engine._analyze_volume("dummy.wav")
    assert score == 1.0


def test_volume_stereo_audio_averaged(mocker):
    """Stereo arrays must be averaged across channels before RMS calculation."""
    stereo = np.ones((16000, 2), dtype=np.float32) * 0.3
    mocker.patch("soundfile.read", return_value=(stereo, 16000))
    engine = HeuristicEmotionEngine()
    score = engine._analyze_volume("dummy.wav")
    assert 0.0 < score <= 1.0


def test_volume_empty_audio(mocker):
    """Empty audio array → volume score of 0, no crash."""
    mocker.patch("soundfile.read", return_value=(np.array([]), 16000))
    engine = HeuristicEmotionEngine()
    score = engine._analyze_volume("dummy.wav")
    assert score == 0.0


def test_volume_read_failure_returns_zero(mocker):
    """If soundfile.read raises, a warning is logged and score 0.0 is returned."""
    mocker.patch("soundfile.read", side_effect=OSError("File not found"))
    engine = HeuristicEmotionEngine()
    score = engine._analyze_volume("nonexistent.wav")
    assert score == 0.0


# ── Speed Analysis ────────────────────────────────────────────────────────────

def test_speed_zero_duration():
    """Zero duration must not divide by zero — returns 0.0."""
    engine = HeuristicEmotionEngine()
    score = engine._analyze_speed("hello world", duration=0.0)
    assert score == 0.0


def test_speed_empty_transcript():
    """Empty transcript returns 0.0."""
    engine = HeuristicEmotionEngine()
    score = engine._analyze_speed("", duration=3.0)
    assert score == 0.0


def test_speed_normal_wpm():
    """Normal speaking speed (~150 WPM) should yield score near 0."""
    # 7 words in 2.8s = 150 WPM
    engine = HeuristicEmotionEngine()
    score = engine._analyze_speed("one two three four five six seven", duration=2.8)
    assert score == pytest.approx(0.0, abs=0.05)


def test_speed_fast_wpm():
    """Very fast speech (>200 WPM) should yield a positive score."""
    # 20 words in 4s = 300 WPM
    words = " ".join(["word"] * 20)
    engine = HeuristicEmotionEngine()
    score = engine._analyze_speed(words, duration=4.0)
    assert score > 0.0


# ── Punctuation Analysis ──────────────────────────────────────────────────────

def test_punctuation_empty_transcript():
    engine = HeuristicEmotionEngine()
    assert engine._analyze_punctuation("") == 0.0


def test_punctuation_exclamations():
    """Three exclamation marks should yield a positive score."""
    engine = HeuristicEmotionEngine()
    score = engine._analyze_punctuation("I hate this!!! It is awful!")
    assert score > 0.0


def test_punctuation_all_caps_words():
    """All-caps words should contribute to the score."""
    engine = HeuristicEmotionEngine()
    score = engine._analyze_punctuation("I am SO ANGRY about this")
    assert score > 0.0


def test_punctuation_capped_at_one():
    """Score must never exceed 1.0 regardless of input."""
    engine = HeuristicEmotionEngine()
    score = engine._analyze_punctuation("!!!!!!! HATE RAGE FURY ANGER NOW !!!!!")
    assert score <= 1.0


# ── Keyword Analysis ──────────────────────────────────────────────────────────

def test_keywords_empty_transcript():
    engine = HeuristicEmotionEngine()
    assert engine._analyze_keywords("") == 0.0


def test_keywords_no_match():
    engine = HeuristicEmotionEngine()
    score = engine._analyze_keywords("I love my cat and the sunny day.")
    assert score == 0.0


def test_keywords_single_match():
    engine = HeuristicEmotionEngine()
    score = engine._analyze_keywords("I am furious about this.")
    assert score == pytest.approx(0.5)


def test_keywords_multiple_matches():
    engine = HeuristicEmotionEngine()
    score = engine._analyze_keywords("I hate this stupid situation.")
    assert score == pytest.approx(1.0)


def test_keywords_case_insensitive():
    """Keywords must match regardless of casing (HATE == hate)."""
    engine = HeuristicEmotionEngine()
    score = engine._analyze_keywords("I HATE this!!!")
    assert score > 0.0


# ── Full analyze() ────────────────────────────────────────────────────────────

def test_analyze_neutral_full(mocker):
    mocker.patch("soundfile.read", return_value=(np.zeros(16000), 16000))
    engine = HeuristicEmotionEngine()
    result = engine.analyze("dummy.wav", "Hello, how are you today?", duration=3.0)
    assert result.emotion == "neutral"
    assert 1 <= result.level <= 5
    assert 0.0 <= result.confidence <= 1.0


def test_analyze_angry_full(mocker):
    mocker.patch("soundfile.read", return_value=(np.ones(16000) * 0.3, 16000))
    engine = HeuristicEmotionEngine()
    result = engine.analyze("dummy.wav", "I am so ANGRY and furious right now!", duration=2.0)
    assert result.emotion == "anger"
    assert result.level >= 3


def test_analyze_high_confidence_long_audio(mocker):
    """Longer audio (>=3s) should produce high confidence."""
    mocker.patch("soundfile.read", return_value=(np.ones(16000) * 0.3, 16000))
    engine = HeuristicEmotionEngine()
    result = engine.analyze("dummy.wav", "I am furious and I hate this!", duration=5.0)
    assert result.confidence >= 0.8


def test_analyze_low_confidence_short_audio(mocker):
    """Short audio (<1s) should produce low confidence."""
    mocker.patch("soundfile.read", return_value=(np.zeros(16000), 16000))
    engine = HeuristicEmotionEngine()
    result = engine.analyze("dummy.wav", "Hi", duration=0.5)
    assert result.confidence < 0.5


def test_analyze_level_bounds(mocker):
    """Anger level must always be in range 1–5."""
    mocker.patch("soundfile.read", return_value=(np.zeros(16000), 16000))
    engine = HeuristicEmotionEngine()
    result = engine.analyze("dummy.wav", "", duration=1.0)
    assert 1 <= result.level <= 5

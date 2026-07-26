"""
Shared test fixtures for Emotion Guardian test suite.
"""
import os

import numpy as np
import pytest
import soundfile as sf

# Set env vars before any app imports to prevent Settings validation errors
os.environ.setdefault("OPENROUTER_API_KEY", "fake_api_key_for_testing")


@pytest.fixture()
def mock_settings(mocker):
    """
    Provides a fully-configured mock Settings object.
    Patches get_settings() everywhere so no real .env is needed during tests.
    """
    settings = mocker.MagicMock()
    settings.openrouter_api_key = "fake_api_key"
    settings.database_url = "postgresql+asyncpg://user:pass@localhost/test_db"
    settings.openrouter_model = "openrouter/auto"
    settings.llm_temperature = 0.7
    settings.llm_max_tokens = 150
    settings.whisper_model = "base"
    settings.whisper_device = "auto"
    settings.whisper_compute_type = "default"
    settings.sample_rate = 16000
    settings.audio_channels = 1
    settings.log_level = "INFO"

    mocker.patch("app.core.config.get_settings", return_value=settings)
    return settings


@pytest.fixture()
def real_wav_file(tmp_path):
    """
    Creates a real temporary WAV file containing a 1-second 440Hz sine wave
    at 16000 Hz mono. Useful for tests that exercise audio file I/O.
    """
    sample_rate = 16000
    duration = 1.0
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    audio = (np.sin(2 * np.pi * 440 * t) * 0.3).astype(np.float32)

    path = tmp_path / "test_audio.wav"
    sf.write(str(path), audio, sample_rate)
    return path


@pytest.fixture()
def silent_wav_file(tmp_path):
    """
    Creates a real temporary WAV file containing pure silence.
    """
    sample_rate = 16000
    audio = np.zeros(sample_rate, dtype=np.float32)

    path = tmp_path / "silent_audio.wav"
    sf.write(str(path), audio, sample_rate)
    return path

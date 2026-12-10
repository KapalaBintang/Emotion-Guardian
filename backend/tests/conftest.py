"""
Shared test fixtures for Emotion Guardian test suite.
"""
import os
import uuid

import numpy as np
import pytest
import soundfile as sf

# Set env vars before any app imports to prevent Settings validation errors
os.environ.setdefault("OPENROUTER_API_KEY", "fake_api_key_for_testing")


@pytest.fixture()
def mock_settings(mocker):
    """
    Provides a fully-configured mock Settings object.
    Patches get_settings() in core.config and common consumers so no real .env is needed.
    """
    settings = mocker.MagicMock()
    settings.openrouter_api_key = "fake_api_key"
    settings.prompt_version = "v1"
    settings.openrouter_base_url = "https://openrouter.ai/api/v1"
    settings.database_url = "postgresql+asyncpg://user:pass@localhost/test_db"
    settings.default_user_id = uuid.UUID("00000000-0000-0000-0000-000000000001")
    settings.default_user_name = "default"
    settings.cors_origins = "http://localhost:3000"
    settings.cors_origins_list = ["http://localhost:3000"]
    settings.openrouter_model = "openrouter/auto"
    settings.llm_temperature = 0.7
    settings.llm_max_tokens = 150
    settings.llm_timeout_s = 10.0
    settings.llm_connect_timeout_s = 2.0
    settings.llm_price_per_1k_input = None
    settings.llm_price_per_1k_output = None
    settings.whisper_model = "base"
    settings.whisper_device = "auto"
    settings.whisper_compute_type = "default"
    settings.whisper_language = None
    settings.whisper_cpu_threads = 4
    settings.whisper_num_workers = 2
    settings.sample_rate = 16000
    settings.audio_channels = 1
    settings.log_level = "INFO"
    settings.mqtt_host = "localhost"
    settings.mqtt_port = 1883
    settings.mqtt_qos = 1
    settings.mqtt_retain = False

    mocker.patch("app.core.config.get_settings", return_value=settings)
    mocker.patch("app.llm.openrouter.get_settings", return_value=settings)
    mocker.patch("app.audio.whisper.get_settings", return_value=settings)
    mocker.patch("app.audio.vad.get_settings", return_value=settings)
    return settings


@pytest.fixture()
def real_wav_file(tmp_path):
    """
    Creates a synthetic temporary WAV file containing a 1-second 440Hz sine wave
    at 16000 Hz mono. Replaces any tracked dummy.wav file.
    """
    sample_rate = 16000
    duration = 1.0
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    audio = (np.sin(2 * np.pi * 440 * t) * 0.3).astype(np.float32)

    path = tmp_path / "synthetic_tone.wav"
    sf.write(str(path), audio, sample_rate)
    return path


@pytest.fixture()
def silent_wav_file(tmp_path):
    """Creates a synthetic temporary WAV file containing 1 second of pure silence."""
    sample_rate = 16000
    audio = np.zeros(sample_rate, dtype=np.float32)

    path = tmp_path / "synthetic_silence.wav"
    sf.write(str(path), audio, sample_rate)
    return path

from functools import lru_cache

from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Central configuration for Emotion Guardian.
    All values are read from environment variables or .env file.
    """

    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/emotion_guardian"

    # LLM — OpenRouter
    openrouter_api_key: str
    openrouter_model: str = "openai/gpt-oss-20b:free"
    llm_temperature: float = 0.7
    llm_max_tokens: int = 150

    # Whisper
    whisper_model: str = "tiny"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"

    # Audio
    sample_rate: int = 16000
    audio_channels: int = 1

    # Streaming & Endpoint Detection
    speech_threshold: float = 0.5
    silence_threshold_ms: int = 700
    no_speech_timeout_ms: int = 5000
    max_recording_length_s: int = 30
    audio_chunk_size_samples: int = 512

    # App
    log_level: str = "INFO"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Returns a cached singleton of Settings."""
    return Settings()

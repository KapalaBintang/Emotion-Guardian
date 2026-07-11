from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    """
    Central configuration for Emotion Guardian.
    All values are read from environment variables or .env file.
    """

    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8")

    # LLM
    google_api_key: str
    gemini_model: str = "gemini-2.5-flash"
    gemini_temperature: float = 0.7
    gemini_max_tokens: int = 100

    # Whisper
    whisper_model: str = "base"
    whisper_device: str = "auto"
    whisper_compute_type: str = "default"

    # Audio
    sample_rate: int = 16000
    audio_channels: int = 1

    # App
    log_level: str = "INFO"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Returns a cached singleton of Settings."""
    return Settings()

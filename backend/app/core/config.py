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

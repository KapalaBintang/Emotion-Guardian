import uuid
from functools import lru_cache
from typing import Literal

from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Central configuration for Emotion Guardian.
    All values are read from environment variables or .env file.
    """

    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Execution Modes (set to "mock" for demos/testing without a mic or API key)
    llm_provider: Literal["openrouter", "mock"] = "openrouter"
    audio_input_mode: Literal["microphone", "mock"] = "microphone"

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/emotion_guardian"

    # Default User (auto-seeded on startup; used when user_id is omitted)
    default_user_id: uuid.UUID = uuid.UUID("00000000-0000-0000-0000-000000000001")
    default_user_name: str = "default"

    # API & Security
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # LLM — OpenRouter (required only when llm_provider == "openrouter")
    prompt_version: str = "v1"
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_model: str = "google/gemini-2.5-flash"
    llm_temperature: float = 0.7
    llm_max_tokens: int = 60
    llm_timeout_s: float = 10.0
    llm_connect_timeout_s: float = 2.0
    llm_price_per_1k_input: float | None = None
    llm_price_per_1k_output: float | None = None

    # Whisper STT
    whisper_model: str = "tiny"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"
    whisper_language: str | None = None  # e.g. "en", "id", or None for auto-detect
    whisper_cpu_threads: int = 4
    whisper_num_workers: int = 2

    # Audio
    sample_rate: int = 16000
    audio_channels: int = 1

    # Streaming & Endpoint Detection
    speech_threshold: float = 0.5
    silence_threshold_ms: int = 1000
    no_speech_timeout_ms: int = 5000
    max_recording_length_s: int = 30
    audio_chunk_size_samples: int = 512

    # Continuous Stream Pipeline (experimental)
    stream_sample_rate: int = 16000
    frame_duration_ms: int = 30
    pre_roll_ms: int = 500
    max_utterance_seconds: int = 30
    cooldown_ms: int = 2000
    enable_stream_mode: bool = False

    # App
    log_level: str = "INFO"
    log_format: Literal["text", "json"] = "text"

    # MQTT
    mqtt_host: str = "localhost"
    mqtt_port: int = 1883
    mqtt_username: str | None = None
    mqtt_password: str | None = None
    mqtt_keepalive: int = 60
    mqtt_tls: bool = False
    mqtt_client_id: str = "emotion_guardian_backend"
    mqtt_qos: int = 1
    mqtt_retain: bool = False

    @property
    def is_mock_mode(self) -> bool:
        """Returns True if either LLM or audio capture is running in mock/demo mode."""
        return self.llm_provider == "mock" or self.audio_input_mode == "mock"

    @property
    def cors_origins_list(self) -> list[str]:
        """Parses comma-separated CORS_ORIGINS into a list."""
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        return origins or ["http://localhost:3000"]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Returns a cached singleton of Settings."""
    return Settings()

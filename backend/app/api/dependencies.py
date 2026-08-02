from functools import lru_cache

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.audio.endpoint import EndpointDetector
from app.audio.stream import VoiceStream
from app.audio.buffer import AudioBuffer
from app.audio.state import RecordingStateMachine
from app.audio.vad import VoiceActivityDetector
from app.audio.whisper import WhisperService
from app.core.config import get_settings
from app.core.database import get_db
from app.emotion.engine import HeuristicEmotionEngine
from app.llm.openrouter import OpenRouterService
from app.services.ai import AIService
from app.services.decision import DecisionEngine
from app.services.memory import MemoryService
from app.services.mqtt_service import MQTTService


@lru_cache(maxsize=1)
def get_ai_service() -> AIService:
    """
    Lazily creates and caches the AIService singleton.

    All sub-services (including Silero VAD model download and OpenRouter API key
    validation) are deferred until the first incoming request — not at import/startup
    time. This ensures the server starts cleanly even in test environments without a
    .env file.
    """
    settings = get_settings()
    vad = VoiceActivityDetector()
    stream = VoiceStream(
        sample_rate=settings.sample_rate,
        channels=settings.audio_channels,
        chunk_size=settings.audio_chunk_size_samples
    )
    buffer = AudioBuffer(
        sample_rate=settings.sample_rate,
        channels=settings.audio_channels,
        max_length_s=settings.max_recording_length_s
    )
    state_machine = RecordingStateMachine()
    
    endpoint_detector = EndpointDetector(
        stream=stream,
        buffer=buffer,
        vad=vad,
        state_machine=state_machine
    )

    return AIService(
        endpoint_detector=endpoint_detector,
        vad=vad,
        whisper=WhisperService(),
        emotion_engine=HeuristicEmotionEngine(),
        decision_engine=DecisionEngine(),
        llm=OpenRouterService(),
        mqtt_service=MQTTService(),
    )


async def get_memory_service(
    session: AsyncSession = Depends(get_db),
) -> MemoryService:
    """
    Provides a per-request MemoryService instance backed by an async DB session.
    The session lifecycle (open/close) is managed by get_db().
    """
    return MemoryService(session)

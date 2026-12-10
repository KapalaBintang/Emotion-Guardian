import logging
from functools import lru_cache
from typing import Any

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.emotion.engine import HeuristicEmotionEngine
from app.llm.base import LLMProvider
from app.services.ai import AIService
from app.services.decision import DecisionEngine
from app.services.memory import MemoryService
from app.services.mqtt_service import MQTTService

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_ai_service() -> AIService:
    """
    Lazily creates and caches the AIService singleton.

    Heavy ML dependencies (torch / Silero VAD / faster-whisper) and OpenRouter
    clients are imported only when real microphone/LLM modes are active. In
    mock mode, lightweight offline stubs are used so startup stays fast and
    requires neither a microphone nor an API key.
    """
    settings = get_settings()

    endpoint_detector: Any
    vad: Any
    whisper: Any

    if settings.audio_input_mode == "mock":
        from app.audio.mock import (
            MockEndpointDetector,
            MockVoiceActivityDetector,
            MockWhisperService,
        )

        logger.warning(
            "AUDIO_INPUT_MODE=mock — using synthetic audio and mock transcripts "
            "(torch/faster-whisper not loaded). For demos and testing only."
        )
        endpoint_detector = MockEndpointDetector(sample_rate=settings.sample_rate)
        vad = MockVoiceActivityDetector()
        whisper = MockWhisperService(endpoint_detector)
    else:
        from app.audio.buffer import AudioBuffer
        from app.audio.endpoint import EndpointDetector
        from app.audio.state import RecordingStateMachine
        from app.audio.stream import VoiceStream
        from app.audio.vad import VoiceActivityDetector
        from app.audio.whisper import WhisperService

        vad = VoiceActivityDetector()
        stream = VoiceStream(
            sample_rate=settings.sample_rate,
            channels=settings.audio_channels,
            chunk_size=settings.audio_chunk_size_samples,
        )
        buffer = AudioBuffer(
            sample_rate=settings.sample_rate,
            channels=settings.audio_channels,
            max_length_s=settings.max_recording_length_s,
        )
        state_machine = RecordingStateMachine()
        endpoint_detector = EndpointDetector(
            stream=stream,
            buffer=buffer,
            vad=vad,
            state_machine=state_machine,
        )
        whisper = WhisperService()

    llm: LLMProvider
    if settings.llm_provider == "mock":
        from app.llm.mock import MockLLMService

        logger.warning(
            "LLM_PROVIDER=mock — using deterministic mock LLM responses "
            "(no OpenRouter API calls). For demos and testing only."
        )
        llm = MockLLMService()
    else:
        from app.llm.openrouter import OpenRouterService

        llm = OpenRouterService()

    return AIService(
        endpoint_detector=endpoint_detector,
        vad=vad,
        whisper=whisper,
        emotion_engine=HeuristicEmotionEngine(),
        decision_engine=DecisionEngine(),
        llm=llm,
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

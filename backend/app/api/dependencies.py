from functools import lru_cache

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.audio.recorder import AudioRecorder
from app.audio.vad import VoiceActivityDetector
from app.audio.whisper import WhisperService
from app.core.database import get_db
from app.emotion.engine import HeuristicEmotionEngine
from app.llm.openrouter import OpenRouterService
from app.services.ai import AIService
from app.services.decision import DecisionEngine
from app.services.memory import MemoryService


@lru_cache(maxsize=1)
def get_ai_service() -> AIService:
    """
    Lazily creates and caches the AIService singleton.

    All sub-services (including Silero VAD model download and OpenRouter API key
    validation) are deferred until the first incoming request — not at import/startup
    time. This ensures the server starts cleanly even in test environments without a
    .env file.
    """
    return AIService(
        recorder=AudioRecorder(),
        vad=VoiceActivityDetector(),
        whisper=WhisperService(),
        emotion_engine=HeuristicEmotionEngine(),
        decision_engine=DecisionEngine(),
        llm=OpenRouterService(),
    )


async def get_memory_service(
    session: AsyncSession = Depends(get_db),
) -> MemoryService:
    """
    Provides a per-request MemoryService instance backed by an async DB session.
    The session lifecycle (open/close) is managed by get_db().
    """
    return MemoryService(session)

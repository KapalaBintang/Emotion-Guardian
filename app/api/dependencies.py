from fastapi import Depends
from app.audio.recorder import AudioRecorder
from app.audio.vad import VoiceActivityDetector
from app.audio.whisper import WhisperService
from app.emotion.engine import HeuristicEmotionEngine
from app.llm.gemini import GeminiService
from app.services.ai import AIService

# Singleton instances (for simplicity in dependency injection, typically you might use a container)
_recorder = AudioRecorder()
_vad = VoiceActivityDetector()
_whisper = WhisperService()
_emotion = HeuristicEmotionEngine()
_gemini = GeminiService()

def get_ai_service() -> AIService:
    return AIService(
        recorder=_recorder,
        vad=_vad,
        whisper=_whisper,
        emotion_engine=_emotion,
        gemini=_gemini
    )

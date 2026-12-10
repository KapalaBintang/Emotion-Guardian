"""
Integration tests for the full AI pipeline.

Exercises real AIService + real HeuristicEmotionEngine + real DecisionEngine
with mocked external I/O (microphone EndpointDetector, Whisper, OpenRouter LLM, DB, MQTT)
and synthetic WAV files.
"""
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import numpy as np
import pytest
import soundfile as sf

from app.emotion.engine import HeuristicEmotionEngine
from app.schemas.pipeline import PipelineResult
from app.services.ai import AIService
from app.services.decision import DecisionEngine


def _write_wav(path: Path, amplitude: float, duration_s: float = 2.0, sr: int = 16000) -> Path:
    t = np.linspace(0, duration_s, int(sr * duration_s), endpoint=False)
    audio = (np.sin(2 * np.pi * 440 * t) * amplitude).astype(np.float32)
    sf.write(str(path), audio, sr)
    return path


def _make_memory_service(user_id: uuid.UUID):
    mem = MagicMock()
    mem.get_user_by_id = AsyncMock(return_value=MagicMock(id=user_id))
    mem.get_active_conversation = AsyncMock(return_value=MagicMock(id=uuid.uuid4()))
    mem.get_conversation_history = AsyncMock(return_value=[])
    mem.log_interaction = AsyncMock()
    return mem


class TestFullPipelineIntegration:

    @pytest.mark.asyncio
    async def test_calm_interaction_flows_to_llm_and_persists(self, tmp_path):
        wav = _write_wav(tmp_path / "calm.wav", amplitude=0.02, duration_s=3.0)
        uid = uuid.uuid4()

        detector = MagicMock()
        detector.record.return_value = {"Recording duration": 3.0}
        whisper = MagicMock()
        whisper.transcribe.return_value = MagicMock(text="Halo, hari ini cukup santai.")
        llm = MagicMock()
        llm.chat = AsyncMock(return_value=MagicMock(response="Senang mendengarnya!"))
        mqtt = MagicMock()
        mqtt.notify_high_anger = AsyncMock()
        mqtt.notify_processing = AsyncMock()
        mqtt.publish_action = AsyncMock()
        mem = _make_memory_service(uid)

        service = AIService(
            endpoint_detector=detector,
            vad=MagicMock(),
            whisper=whisper,
            emotion_engine=HeuristicEmotionEngine(),
            decision_engine=DecisionEngine(),
            llm=llm,
            mqtt_service=mqtt,
        )

        result = await service.process_interaction(
            duration=3, user_id=uid, memory_service=mem, temp_audio_path=wav
        )

        assert isinstance(result, PipelineResult)
        assert result.speech_detected is True
        assert result.emotion == "neutral"
        assert result.anger_level == 1
        assert result.decision.reward_type == "positive_reinforcement"
        assert result.ai_response == "Senang mendengarnya!"
        llm.chat.assert_awaited_once()
        mem.log_interaction.assert_awaited_once()
        assert not wav.exists()

    @pytest.mark.asyncio
    async def test_extreme_rage_bypasses_llm_with_real_emotion_and_decision_engines(self, tmp_path):
        """Loud synthetic audio + extreme profanity reaches Level 5 and deterministically blocks LLM."""
        wav = _write_wav(tmp_path / "rage.wav", amplitude=0.8, duration_s=1.5)
        uid = uuid.uuid4()

        detector = MagicMock()
        detector.record.return_value = {"Recording duration": 1.5}
        whisper = MagicMock()
        whisper.transcribe.return_value = MagicMock(
            text="FUCKING STUPID BANGSAT ANJING GOBLOK BANGET!!!"
        )
        llm = MagicMock()
        llm.chat = AsyncMock(return_value=MagicMock(response="Should never be called"))
        mqtt = MagicMock()
        mqtt.notify_high_anger = AsyncMock()
        mqtt.notify_processing = AsyncMock()
        mqtt.publish_action = AsyncMock()
        mem = _make_memory_service(uid)

        service = AIService(
            endpoint_detector=detector,
            vad=MagicMock(),
            whisper=whisper,
            emotion_engine=HeuristicEmotionEngine(),
            decision_engine=DecisionEngine(),
            llm=llm,
            mqtt_service=mqtt,
        )

        result = await service.process_interaction(
            duration=2, user_id=uid, memory_service=mem, temp_audio_path=wav
        )

        assert result.anger_level == 5
        assert result.emotion == "anger"
        assert result.decision.system_action == "block_llm"
        llm.chat.assert_not_awaited()
        mqtt.notify_high_anger.assert_awaited_once_with(5)
        mqtt.publish_action.assert_awaited_once()
        mem.log_interaction.assert_awaited_once()
        assert not wav.exists()

    @pytest.mark.asyncio
    async def test_silent_pipeline_short_circuits(self, tmp_path):
        wav = _write_wav(tmp_path / "silent.wav", amplitude=0.0, duration_s=1.0)
        uid = uuid.uuid4()

        detector = MagicMock()
        detector.record.return_value = {"Recording duration": 0}
        whisper = MagicMock()
        llm = MagicMock()
        llm.chat = AsyncMock()
        mem = _make_memory_service(uid)

        service = AIService(
            endpoint_detector=detector,
            vad=MagicMock(),
            whisper=whisper,
            emotion_engine=HeuristicEmotionEngine(),
            decision_engine=DecisionEngine(),
            llm=llm,
        )

        result = await service.process_interaction(
            duration=2, user_id=uid, memory_service=mem, temp_audio_path=wav
        )

        assert result.speech_detected is False
        assert result.transcript is None
        whisper.transcribe.assert_not_called()
        llm.chat.assert_not_awaited()
        assert not wav.exists()

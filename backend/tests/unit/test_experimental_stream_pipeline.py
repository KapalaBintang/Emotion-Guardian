"""
Simulation tests for the EXPERIMENTAL StreamPipeline.

Verifies end-to-end event flow (with real audio duration extraction) and
barge-in interrupt handling (calling MQTTService.notify_interrupt instead of
the previously broken publish_raw call).
"""
import asyncio
import io
from unittest.mock import AsyncMock, MagicMock

import numpy as np
import pytest
import soundfile as sf

from app.emotion.engine import HeuristicEmotionEngine
from app.experimental.conversation_state import ConversationState, ConversationStateManager
from app.experimental.event_bus import EventBus, SpeechEnded, SpeechStarted
from app.experimental.stream_pipeline import StreamPipeline
from app.services.decision import DecisionEngine


def _make_wav_bytes(duration_s: float = 1.5, amplitude: float = 0.15, sr: int = 16000) -> bytes:
    t = np.linspace(0, duration_s, int(sr * duration_s), endpoint=False)
    audio = (np.sin(2 * np.pi * 440 * t) * amplitude).astype(np.float32)
    buf = io.BytesIO()
    sf.write(buf, audio, sr, format="WAV", subtype="PCM_16")
    return buf.getvalue()


class TestExperimentalStreamPipeline:

    @pytest.mark.asyncio
    async def test_simulated_utterance_runs_full_event_flow_with_real_duration(self):
        bus = EventBus()
        state = ConversationStateManager(cooldown_ms=100)

        whisper = MagicMock()
        whisper.transcribe.return_value = MagicMock(text="Halo, saya merasa cukup tenang.")

        emotion = HeuristicEmotionEngine()
        emotion_spy = MagicMock(wraps=emotion.analyze)
        emotion.analyze = emotion_spy  # type: ignore[method-assign]

        decision = DecisionEngine()

        llm = MagicMock()
        llm.chat = AsyncMock(return_value=MagicMock(response="Bagus sekali, tetap tenang!"))

        mqtt = MagicMock()
        mqtt.notify_processing = AsyncMock()
        mqtt.publish_action = AsyncMock()
        mqtt.notify_interrupt = AsyncMock()

        pipeline = StreamPipeline(
            event_bus=bus,
            state_manager=state,
            whisper=whisper,
            emotion_engine=emotion,
            decision_engine=decision,
            llm=llm,
            memory_service=None,
            mqtt_service=mqtt,
        )

        wav_bytes = _make_wav_bytes(duration_s=1.5)
        await bus.publish(SpeechStarted(timestamp=1.0))
        await asyncio.sleep(0.05)
        assert state.state == ConversationState.RECORDING

        await bus.publish(SpeechEnded(audio_data=wav_bytes, timestamp=2.5))

        # Wait briefly for async event chain to complete
        for _ in range(40):
            if state.state == ConversationState.COOLDOWN:
                break
            await asyncio.sleep(0.05)

        assert state.state == ConversationState.COOLDOWN
        emotion_spy.assert_called_once()
        passed_duration = emotion_spy.call_args.args[2]
        assert passed_duration == pytest.approx(1.5, abs=0.05)
        mqtt.publish_action.assert_awaited_once()
        assert pipeline.active_temp_file is None

    @pytest.mark.asyncio
    async def test_interrupt_during_thinking_calls_notify_interrupt(self):
        bus = EventBus()
        state = ConversationStateManager(cooldown_ms=100)

        mqtt = MagicMock()
        mqtt.notify_interrupt = AsyncMock()
        mqtt.notify_processing = AsyncMock()
        mqtt.publish_action = AsyncMock()

        pipeline = StreamPipeline(
            event_bus=bus,
            state_manager=state,
            whisper=MagicMock(),
            emotion_engine=HeuristicEmotionEngine(),
            decision_engine=DecisionEngine(),
            llm=MagicMock(),
            memory_service=None,
            mqtt_service=mqtt,
        )

        # Simulate pipeline in THINKING state with an in-flight task
        state.transition_to(ConversationState.RECORDING)
        state.transition_to(ConversationState.THINKING)
        pipeline.processing_task = asyncio.create_task(asyncio.sleep(10))

        await bus.publish(SpeechStarted(timestamp=3.0))
        await asyncio.sleep(0.05)

        assert pipeline.processing_task.cancelled()
        mqtt.notify_interrupt.assert_awaited_once()
        assert state.state == ConversationState.RECORDING

"""
EXPERIMENTAL: Event-driven continuous voice pipeline with barge-in/interrupt support.

Not wired into main.py. Production traffic uses the request/response AIService
via POST /api/v1/interact.
"""
import asyncio
import logging
import os
import tempfile
import time
import uuid
from pathlib import Path
from typing import Optional

import soundfile as sf

from app.audio.whisper import WhisperService
from app.core.config import get_settings
from app.emotion.base import BaseEmotionEngine
from app.experimental.conversation_state import ConversationState, ConversationStateManager
from app.experimental.event_bus import (
    DecisionGenerated,
    EmotionDetected,
    EventBus,
    HardwareTriggered,
    LLMCompleted,
    SpeechEnded,
    SpeechStarted,
    TranscriptionCompleted,
)
from app.llm.base import LLMProvider
from app.services.decision import DecisionEngine
from app.services.memory import MemoryService
from app.services.mqtt_service import MQTTService

logger = logging.getLogger(__name__)

class StreamPipeline:
    """
    Event-driven coordinator for the AI pipeline.
    Subscribes to events, manages state, and triggers services without blocking.
    """
    def __init__(
        self,
        event_bus: EventBus,
        state_manager: ConversationStateManager,
        whisper: WhisperService,
        emotion_engine: BaseEmotionEngine,
        decision_engine: DecisionEngine,
        llm: LLMProvider,
        memory_service: MemoryService,
        mqtt_service: Optional[MQTTService] = None,
    ):
        self.bus = event_bus
        self.state = state_manager
        self.whisper = whisper
        self.emotion_engine = emotion_engine
        self.decision_engine = decision_engine
        self.llm = llm
        self.memory = memory_service
        self.mqtt = mqtt_service
        self.settings = get_settings()

        # Profiling and Context
        self.timings = {}
        self.pipeline_start_time = 0.0
        self.active_temp_file: Optional[Path] = None
        self.current_user_id: Optional[uuid.UUID] = None
        self.current_conversation_id: Optional[uuid.UUID] = None
        self.current_transcript = ""
        self.current_emotion_result = None

        # Task tracking for interrupts
        self.processing_task: Optional[asyncio.Task] = None

        # Subscriptions
        self.bus.subscribe(SpeechStarted, self.on_speech_started)
        self.bus.subscribe(SpeechEnded, self.on_speech_ended)
        self.bus.subscribe(TranscriptionCompleted, self.on_transcription_completed)
        self.bus.subscribe(EmotionDetected, self.on_emotion_detected)
        self.bus.subscribe(DecisionGenerated, self.on_decision_generated)
        self.bus.subscribe(LLMCompleted, self.on_llm_completed)
        self.bus.subscribe(HardwareTriggered, self.on_hardware_triggered)

    async def on_speech_started(self, event: SpeechStarted):
        """Handles the start of speech. Triggers interrupts if AI is currently responding."""
        # If we were thinking or speaking, this is an interrupt!
        if self.state.state in [ConversationState.THINKING, ConversationState.SPEAKING]:
            logger.warning("[INTERRUPT] User started speaking during AI processing/playback!")
            
            # Cancel ongoing processing
            if self.processing_task and not self.processing_task.done():
                self.processing_task.cancel()
            
            # Reset state
            self.state.reset_to_listening()

            # Signal hardware to stop immediately
            await self.bus.publish(HardwareTriggered(
                action="interrupt",
                payload={"hardware": {"speaker": 0, "servo": "center", "led": "off"}}
            ))
        
        # Now transition to recording if allowed
        if self.state.transition_to(ConversationState.RECORDING):
            logger.info("Pipeline: RECORDING")
            self.timings.clear()
            self.pipeline_start_time = time.perf_counter()
        else:
            logger.debug("SpeechStarted ignored (likely cooldown).")

    async def on_speech_ended(self, event: SpeechEnded):
        if self.state.state != ConversationState.RECORDING:
            return
            
        if not self.state.transition_to(ConversationState.THINKING):
            return

        logger.info("Pipeline: THINKING")
        capture_time = time.perf_counter() - self.pipeline_start_time
        self.timings["Speech Capture"] = capture_time

        # Save audio bytes to a temp file for processing
        fd, path = tempfile.mkstemp(prefix="emotion_guardian_stream_", suffix=".wav")
        os.write(fd, event.audio_data)
        os.close(fd)
        
        self.active_temp_file = Path(path)

        # Dispatch Whisper in a separate task so event loop is not blocked
        self.processing_task = asyncio.create_task(self._run_whisper(self.active_temp_file))

    async def _run_whisper(self, audio_path: Path):
        try:
            start = time.perf_counter()
            # Whisper is synchronous, run in executor
            result = await asyncio.get_event_loop().run_in_executor(
                None, self.whisper.transcribe, audio_path
            )
            self.timings["Whisper"] = time.perf_counter() - start
            
            if result.text.strip():
                self.current_transcript = result.text
                await self.bus.publish(TranscriptionCompleted(text=result.text))
            else:
                logger.info("Pipeline short-circuited: empty transcript.")
                self.state.reset_to_listening()
                self._cleanup_audio()
        except asyncio.CancelledError:
            logger.debug("Whisper task cancelled due to interrupt.")
            self._cleanup_audio()
        except Exception as e:
            logger.error(f"Whisper failed: {e}")
            self.state.reset_to_listening()
            self._cleanup_audio()

    async def on_transcription_completed(self, event: TranscriptionCompleted):
        if self.state.state != ConversationState.THINKING:
            return
            
        logger.info(f"Transcript: {event.text}")
        self.processing_task = asyncio.create_task(self._run_emotion(event.text))

    def _get_audio_duration(self, audio_path: Optional[Path]) -> float:
        """Reads actual WAV duration in seconds for accurate WPM scoring."""
        if not audio_path or not audio_path.exists():
            return 0.0
        try:
            return float(sf.info(str(audio_path)).duration)
        except Exception as e:
            logger.warning(f"Could not read audio duration for {audio_path}: {e}")
            return 0.0

    async def _run_emotion(self, text: str):
        try:
            start = time.perf_counter()
            duration = self._get_audio_duration(self.active_temp_file)
            # Emotion is synchronous, run in executor
            result = await asyncio.get_running_loop().run_in_executor(
                None, self.emotion_engine.analyze, self.active_temp_file, text, duration
            )
            self.timings["Emotion"] = time.perf_counter() - start
            self.current_emotion_result = result
            
            await self.bus.publish(EmotionDetected(emotion=result.emotion, level=result.level))
        except asyncio.CancelledError:
            logger.debug("Emotion task cancelled due to interrupt.")
            self._cleanup_audio()
        except Exception as e:
            logger.error(f"Emotion engine failed: {e}")
            self.state.reset_to_listening()
            self._cleanup_audio()

    async def on_emotion_detected(self, event: EmotionDetected):
        if self.state.state != ConversationState.THINKING:
            return
            
        self.processing_task = asyncio.create_task(self._run_decision(event.level, event.emotion))

    async def _run_decision(self, level: int, emotion: str):
        try:
            start = time.perf_counter()
            decision = await asyncio.get_event_loop().run_in_executor(
                None, self.decision_engine.evaluate, level
            )
            self.timings["Decision"] = time.perf_counter() - start
            
            await self.bus.publish(DecisionGenerated(
                system_action=decision.system_action,
                system_message=decision.system_message,
                decision_obj=decision
            ))
        except asyncio.CancelledError:
            logger.debug("Decision task cancelled due to interrupt.")
            self._cleanup_audio()
        except Exception as e:
            logger.error(f"Decision engine failed: {e}")
            self.state.reset_to_listening()
            self._cleanup_audio()

    async def on_decision_generated(self, event: DecisionGenerated):
        if self.state.state != ConversationState.THINKING:
            return
            
        # Notify device of processing
        await self.bus.publish(HardwareTriggered(
            action="processing",
            payload={"hardware": {"led": "yellow"}}
        ))

        if event.system_action == "block_llm":
            logger.info("Pipeline short-circuited: LLM blocked by DecisionEngine.")
            # Skip LLM, go straight to completed
            await self.bus.publish(LLMCompleted(response=event.system_message or ""))
        else:
            self.processing_task = asyncio.create_task(self._run_llm(event.decision_obj))

    async def _run_llm(self, decision):
        try:
            start = time.perf_counter()
            
            if not self.current_user_id:
                # We need a user to fetch history
                # In real scenario, user ID should be managed outside, but we simulate one for now if None
                pass
                
            history = []
            if self.current_conversation_id and self.memory:
                history = await self.memory.get_conversation_history(self.current_conversation_id, limit=20)
                
            llm_result = await self.llm.chat(
                transcript=self.current_transcript,
                emotion=self.current_emotion_result.emotion if self.current_emotion_result else "neutral",
                level=self.current_emotion_result.level if self.current_emotion_result else 0,
                decision=decision,
                history=history
            )
            
            self.timings["LLM"] = time.perf_counter() - start
            
            await self.bus.publish(LLMCompleted(response=llm_result.response))
        except asyncio.CancelledError:
            logger.debug("LLM task cancelled due to interrupt.")
            self._cleanup_audio()
        except Exception as e:
            logger.error(f"LLM failed: {e}")
            self.state.reset_to_listening()
            self._cleanup_audio()

    async def on_llm_completed(self, event: LLMCompleted):
        if self.state.state != ConversationState.THINKING:
            return

        # Publish MQTT
        start = time.perf_counter()
        
        # In a real scenario we persist to memory here
        if self.memory and self.current_conversation_id:
            try:
                await self.memory.log_interaction(
                    conversation_id=self.current_conversation_id,
                    user_text=self.current_transcript,
                    ai_text=event.response,
                    emotion_label=self.current_emotion_result.emotion if self.current_emotion_result else "neutral",
                    anger_level=self.current_emotion_result.level if self.current_emotion_result else 0,
                )
            except Exception as e:
                logger.error(f"Failed to log to memory: {e}")

        payload = {
            "emotion": self.current_emotion_result.emotion if self.current_emotion_result else "neutral",
            "anger_level": self.current_emotion_result.level if self.current_emotion_result else 0,
            "message": event.response,
        }
        
        await self.bus.publish(HardwareTriggered(action="action", payload=payload))
        self.timings["MQTT"] = time.perf_counter() - start
        
        total = time.perf_counter() - self.pipeline_start_time

        logger.info("==============================")
        logger.info("STREAM PIPELINE")
        for name, value in self.timings.items():
            logger.info(f"{name:<15} {value:.2f} s")
        logger.info(f"{'TOTAL':<15} {total:.2f} s")
        logger.info("==============================")
        
        self._cleanup_audio()

        # Transition to SPEAKING and then COOLDOWN
        if self.state.transition_to(ConversationState.SPEAKING):
            logger.info("Pipeline: SPEAKING")
            # We don't have a way to know exactly when TTS finishes playing on the hardware,
            # so we transition to COOLDOWN immediately for the state manager to enforce minimum wait,
            # while the hardware plays it out.
            self.state.transition_to(ConversationState.COOLDOWN)
            logger.info(f"Pipeline: COOLDOWN ({self.settings.cooldown_ms}ms)")

    async def on_hardware_triggered(self, event: HardwareTriggered):
        """Sends MQTT messages for hardware actions."""
        if not self.mqtt:
            return
            
        try:
            if event.action == "interrupt":
                await self.mqtt.notify_interrupt()
            elif event.action == "processing":
                await self.mqtt.notify_processing()
            elif event.action == "action":
                await self.mqtt.publish_action(
                    emotion=event.payload.get("emotion", "neutral"),
                    anger_level=event.payload.get("anger_level", 1),
                    message=event.payload.get("message", ""),
                )
        except Exception as e:
            logger.error(f"Hardware trigger failed: {e}")

    def _cleanup_audio(self):
        if self.active_temp_file and self.active_temp_file.exists():
            try:
                self.active_temp_file.unlink()
            except Exception as e:
                logger.error(f"Failed to remove temp file {self.active_temp_file}: {e}")
            self.active_temp_file = None

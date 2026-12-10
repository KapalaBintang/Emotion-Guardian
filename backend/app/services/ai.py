import logging
import os
import time
import uuid
from pathlib import Path

from fastapi import HTTPException

from app.audio.endpoint import EndpointDetector
from app.audio.vad import VoiceActivityDetector
from app.audio.whisper import WhisperService
from app.emotion.base import BaseEmotionEngine
from app.llm.base import LLMProvider
from app.schemas.pipeline import PipelineResult
from app.services.decision import DecisionEngine
from app.services.memory import MemoryService
from app.services.mqtt_service import MQTTService

from time import perf_counter

logger = logging.getLogger(__name__)


class AIService:
    """
    Facade orchestrating the full Emotion Guardian AI pipeline:
    EndpointDetector → WhisperService → EmotionEngine → LLMProvider
    """

    def __init__(
        self,
        endpoint_detector: EndpointDetector,
        vad: VoiceActivityDetector,
        whisper: WhisperService,
        emotion_engine: BaseEmotionEngine,
        decision_engine: DecisionEngine,
        llm: LLMProvider,
        mqtt_service: MQTTService | None = None,
    ) -> None:
        """
        Initialises AIService via dependency injection.
        No component is constructed here — callers supply concrete instances.

        Args:
            mqtt_service: Optional MQTT facade. When None, all hardware
                          notifications are silently skipped.
        """
        self.endpoint_detector = endpoint_detector
        self.vad = vad
        self.whisper = whisper
        self.emotion_engine = emotion_engine
        self.decision_engine = decision_engine
        self.llm = llm
        self.mqtt = mqtt_service

    async def process_interaction(
        self,
        duration: int,
        user_id: uuid.UUID,
        memory_service: MemoryService,
        temp_audio_path: str | Path = "temp_interaction.wav",
    ) -> PipelineResult:
        """
        Executes the full AI pipeline end-to-end.

        Steps:
            1. Record audio from the microphone.
            2. Detect speech (short-circuits and returns early if silent).
            3. Transcribe audio (short-circuits if empty transcript).
            4. Detect emotion level.
            5. Generate a calming LLM response.

        The temporary audio file is always deleted after the pipeline finishes,
        regardless of success or early-exit.

        Args:
            duration (int): Duration of the recording in seconds.
            temp_audio_path (str | Path): Path for the temporary WAV file.

        Returns:
            PipelineResult: Unified result with transcript, emotion, and AI response.

        Raises:
            Any exception raised by the underlying services is propagated.
        """
        temp_audio_path = Path(temp_audio_path)
        start_time = time.time()
        logger.info(f"Starting AI pipeline interaction (duration: {duration}s)")

        pipeline_start = perf_counter()

        timings: dict[str, float] = {}

        try:
            # 1. Validate User and Get Conversation
            user = await memory_service.get_user_by_id(user_id)
            if not user:
                raise HTTPException(status_code=404, detail="User not found")
            
            conversation = await memory_service.get_active_conversation(user_id)

            # Step 1 & 2: Streaming Endpoint Detection (Records and performs VAD simultaneously)
            step = perf_counter()

            endpoint_metrics = self.endpoint_detector.record(
                output_path=temp_audio_path,
            )
            
            # Merge metrics
            for k, v in endpoint_metrics.items():
                timings[k] = v

            # If recording duration is 0, it means it timed out waiting for speech
            if endpoint_metrics.get("Recording duration", 0) == 0:
                logger.info("Pipeline short-circuited: no speech detected.")
                return PipelineResult(
                    speech_detected=False,
                    processing_time=time.time() - start_time,
                )

            # Step 3: Whisper — short-circuit on empty transcript
            step = perf_counter()
            transcript_result = self.whisper.transcribe(temp_audio_path)
            timings["Whisper"] = perf_counter() - step
            transcript_text = transcript_result.text
            if not transcript_text:
                logger.info("Pipeline short-circuited: empty transcript after VAD.")
                return PipelineResult(
                    speech_detected=True,
                    transcript="",
                    processing_time=time.time() - start_time,
                )

            logger.debug(f"Transcript: {transcript_text}")
            # Step 4: Emotion Engine
            step = perf_counter()
            emotion_result = self.emotion_engine.analyze(
                audio_path=temp_audio_path,
                transcript=transcript_text,
                duration=endpoint_metrics.get("Recording duration", duration),
            )

            timings["Emotion Analysis"] = perf_counter() - step

            # Step 5: Decision Engine
            step = perf_counter()
            decision = self.decision_engine.evaluate(emotion_result.level)

            timings["Decision Engine"] = perf_counter() - step

            # Notify device of high anger before LLM response
            if emotion_result.level >= 4 and self.mqtt:
                await self.mqtt.notify_high_anger(emotion_result.level)

            if decision.system_action == "block_llm":
                logger.info("Pipeline short-circuited: LLM blocked by DecisionEngine.")
                await memory_service.log_interaction(
                    conversation_id=conversation.id,
                    user_text=transcript_text,
                    ai_text=decision.system_message or "",
                    emotion_label=emotion_result.emotion,
                    anger_level=emotion_result.level,
                )
                if self.mqtt:
                    await self.mqtt.publish_action(
                        emotion=emotion_result.emotion,
                        anger_level=emotion_result.level,
                        message=decision.system_message or "",
                    )
                return PipelineResult(
                    speech_detected=True,
                    transcript=transcript_text,
                    emotion=emotion_result.emotion,
                    anger_level=emotion_result.level,
                    ai_response=decision.system_message or "",
                    decision=decision,
                    processing_time=time.time() - start_time,
                )

            # Fetch history before LLM
            history = await memory_service.get_conversation_history(conversation.id, limit=20)

            # Signal device that AI is thinking
            if self.mqtt:
                await self.mqtt.notify_processing()

            # Step 6: LLM Generation
            step = perf_counter()
            llm_result = await self.llm.chat(
                transcript=transcript_text,
                emotion=emotion_result.emotion,
                level=emotion_result.level,
                decision=decision,
                history=history
            )

            timings["LLM"] = perf_counter() - step

            total = perf_counter() - pipeline_start

            logger.info("=" * 55)
            logger.info("AI PIPELINE PROFILING")

            for name, value in timings.items():
                logger.info(f"{name:<20}: {value:.2f} s")

            logger.info("-" * 55)
            logger.info(f"{'TOTAL':<20}: {total:.2f} s")
            logger.info("=" * 55)

            # Persist the complete interaction
            await memory_service.log_interaction(
                conversation_id=conversation.id,
                user_text=transcript_text,
                ai_text=llm_result.response,
                emotion_label=emotion_result.emotion,
                anger_level=emotion_result.level,
            )

            # Deliver AI response to device hardware
            if self.mqtt:
                await self.mqtt.publish_action(
                    emotion=emotion_result.emotion,
                    anger_level=emotion_result.level,
                    message=llm_result.response,
                )

            return PipelineResult(
                speech_detected=True,
                transcript=transcript_text,
                emotion=emotion_result.emotion,
                anger_level=emotion_result.level,
                ai_response=llm_result.response,
                decision=decision,
                processing_time=time.time() - start_time,
            )

        except Exception as e:
            logger.error(f"Pipeline execution failed: {e}")
            raise

        finally:
            # Always clean up the temp file, regardless of success or failure
            if temp_audio_path.exists():
                temp_audio_path.unlink()
                logger.debug(f"Temporary audio file removed: {temp_audio_path}")

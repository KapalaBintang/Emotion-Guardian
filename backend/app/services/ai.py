import logging
import tempfile
import time
import uuid
from pathlib import Path
from time import perf_counter
from typing import TYPE_CHECKING, Any

from fastapi import HTTPException

from app.emotion.base import BaseEmotionEngine
from app.llm.base import LLMProvider
from app.schemas.pipeline import PipelineResult
from app.services.decision import DecisionEngine
from app.services.memory import MemoryService
from app.services.mqtt_service import MQTTService

if TYPE_CHECKING:
    from app.audio.endpoint import EndpointDetector
    from app.audio.vad import VoiceActivityDetector
    from app.audio.whisper import WhisperService

logger = logging.getLogger(__name__)


class AIService:
    """
    Facade orchestrating the full Emotion Guardian AI pipeline:
    EndpointDetector → WhisperService → EmotionEngine → DecisionEngine → LLMProvider
    """

    def __init__(
        self,
        endpoint_detector: "EndpointDetector | Any",
        vad: "VoiceActivityDetector | Any",
        whisper: "WhisperService | Any",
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
        temp_audio_path: str | Path | None = None,
        mock_transcript: str | None = None,
    ) -> PipelineResult:
        """
        Executes the full AI pipeline end-to-end.

        Steps:
            1. Record audio from the microphone into a unique temporary WAV file.
            2. Detect speech (short-circuits and returns early if silent).
            3. Transcribe audio (short-circuits if empty transcript).
            4. Detect emotion level.
            5. Evaluate deterministic DecisionEngine rules.
            6. Generate a calming LLM response (unless blocked at Level 5).

        The temporary audio file is always deleted in a finally block,
        regardless of success, early-exit, or exception.
        """
        if temp_audio_path is None:
            with tempfile.NamedTemporaryFile(
                prefix="emotion_guardian_", suffix=".wav", delete=False
            ) as tmp_file:
                resolved_audio_path = Path(tmp_file.name)
        else:
            resolved_audio_path = Path(temp_audio_path)

        start_time = time.time()
        logger.info(
            "pipeline_start duration_s=%s user_id=%s",
            duration,
            user_id,
        )

        pipeline_start = perf_counter()

        timings: dict[str, float] = {}

        try:
            # 1. Validate User and Get Conversation
            user = await memory_service.get_user_by_id(user_id)
            if not user:
                raise HTTPException(status_code=404, detail="User not found")
            
            conversation = await memory_service.get_active_conversation(user_id)

            # Step 1 & 2: Streaming Endpoint Detection (Records and performs VAD simultaneously)
            if mock_transcript is not None:
                endpoint_metrics = self.endpoint_detector.record(
                    output_path=resolved_audio_path,
                    override_transcript=mock_transcript,
                )
            else:
                endpoint_metrics = self.endpoint_detector.record(
                    output_path=resolved_audio_path,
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
            transcript_result = self.whisper.transcribe(resolved_audio_path)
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
                audio_path=resolved_audio_path,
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
            # Always clean up the temp file, regardless of success, early-exit, or failure
            try:
                if resolved_audio_path.exists():
                    resolved_audio_path.unlink()
                    logger.debug(f"Temporary audio file removed: {resolved_audio_path}")
            except OSError as cleanup_err:
                logger.warning(f"Failed to remove temporary audio file {resolved_audio_path}: {cleanup_err}")

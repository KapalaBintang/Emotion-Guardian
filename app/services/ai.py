import logging
import os
import time
from pathlib import Path

from app.audio.recorder import AudioRecorder
from app.audio.vad import VoiceActivityDetector
from app.audio.whisper import WhisperService
from app.emotion.base import BaseEmotionEngine
from app.llm.base import LLMProvider
from app.services.decision import DecisionEngine
from app.schemas.pipeline import PipelineResult

logger = logging.getLogger(__name__)


class AIService:
    """
    Facade orchestrating the full Emotion Guardian AI pipeline:
    AudioRecorder → VoiceActivityDetector → WhisperService → EmotionEngine → LLMProvider
    """

    def __init__(
        self,
        recorder: AudioRecorder,
        vad: VoiceActivityDetector,
        whisper: WhisperService,
        emotion_engine: BaseEmotionEngine,
        decision_engine: DecisionEngine,
        llm: LLMProvider,
    ) -> None:
        """
        Initialises AIService via dependency injection.
        No component is constructed here — callers supply concrete instances.
        """
        self.recorder = recorder
        self.vad = vad
        self.whisper = whisper
        self.emotion_engine = emotion_engine
        self.decision_engine = decision_engine
        self.llm = llm

    def process_interaction(
        self,
        duration: int = 5,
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

        try:
            # Step 1: Record
            audio_path = self.recorder.record(duration=duration, output_path=temp_audio_path)

            # Step 2: VAD — short-circuit on silence
            vad_result = self.vad.detect(audio_path)
            if not vad_result["speech_detected"]:
                logger.info("Pipeline short-circuited: no speech detected.")
                return PipelineResult(
                    speech_detected=False,
                    processing_time=time.time() - start_time,
                )

            # Step 3: Whisper — short-circuit on empty transcript
            transcript_result = self.whisper.transcribe(audio_path)
            transcript_text = transcript_result.text
            if not transcript_text:
                logger.info("Pipeline short-circuited: empty transcript after VAD.")
                return PipelineResult(
                    speech_detected=True,
                    transcript="",
                    processing_time=time.time() - start_time,
                )

            print(f"Transcript: {transcript_text}")
            # Step 4: Emotion Engine
            emotion_result = self.emotion_engine.analyze(
                audio_path=audio_path,
                transcript=transcript_text,
            )

            # Step 5: Decision Engine
            decision = self.decision_engine.evaluate(emotion_result.anger_level)

            if decision.system_action == "block_llm":
                logger.info("Pipeline short-circuited: LLM blocked by DecisionEngine.")
                return PipelineResult(
                    speech_detected=True,
                    transcript=transcript_text,
                    emotion=emotion_result.emotion_label,
                    anger_level=emotion_result.anger_level,
                    ai_response=decision.system_message or "",
                    decision=decision,
                    processing_time=time.time() - start_time,
                )

            # Step 6: LLM Generation
            llm_result = self.llm.chat(
                transcript=transcript_text,
                emotion=emotion_result.emotion_label,
                level=emotion_result.anger_level,
                decision=decision,
            )

            return PipelineResult(
                speech_detected=True,
                transcript=transcript_text,
                emotion=emotion_result.emotion_label,
                anger_level=emotion_result.anger_level,
                ai_response=llm_result.text,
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

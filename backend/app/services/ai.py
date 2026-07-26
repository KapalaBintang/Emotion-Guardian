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

from time import perf_counter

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

        pipeline_start = perf_counter()

        timings: dict[str, float] = {}

        try:
            # Step 1: Record
            step = perf_counter()

            audio_path = self.recorder.record(
            duration=duration,
            output_path=temp_audio_path,
            )

            timings["Audio Recording"] = perf_counter() - step


            # Step 2: VAD — short-circuit on silence
            step = perf_counter()
            vad_result = self.vad.detect(audio_path)
            if not vad_result["speech_detected"]:
                logger.info("Pipeline short-circuited: no speech detected.")
                return PipelineResult(
                    speech_detected=False,
                    processing_time=time.time() - start_time,
                )

            timings["Voice Detection"] = perf_counter() - step

            # Step 3: Whisper — short-circuit on empty transcript
            step = perf_counter()
            transcript_result = self.whisper.transcribe(audio_path)
            timings["Whisper"] = perf_counter() - step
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
            step = perf_counter()
            emotion_result = self.emotion_engine.analyze(
                audio_path=audio_path,
                transcript=transcript_text,
                duration=float(duration),
            )

            timings["Emotion Analysis"] = perf_counter() - step

            # Step 5: Decision Engine
            step = perf_counter()
            decision = self.decision_engine.evaluate(emotion_result.level)

            timings["Decision Engine"] = perf_counter() - step

            if decision.system_action == "block_llm":
                logger.info("Pipeline short-circuited: LLM blocked by DecisionEngine.")
                return PipelineResult(
                    speech_detected=True,
                    transcript=transcript_text,
                    emotion=emotion_result.emotion,
                    anger_level=emotion_result.level,
                    ai_response=decision.system_message or "",
                    decision=decision,
                    processing_time=time.time() - start_time,
                )

            # Step 6: LLM Generation
            step = perf_counter()
            llm_result = self.llm.chat(
                transcript=transcript_text,
                emotion=emotion_result.emotion,
                level=emotion_result.level,
                decision=decision,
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

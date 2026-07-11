import logging
import time
import os
from app.audio.recorder import AudioRecorder
from app.audio.vad import VoiceActivityDetector
from app.audio.whisper import WhisperService
from app.emotion.base import BaseEmotionEngine
from app.llm.gemini import GeminiService
from app.schemas.pipeline import PipelineResult

logger = logging.getLogger(__name__)

class AIService:
    """
    The main orchestrator for the Emotion Guardian AI pipeline.
    It encapsulates Recorder, VAD, Whisper, Emotion Engine, and Gemini.
    """

    def __init__(
        self,
        recorder: AudioRecorder,
        vad: VoiceActivityDetector,
        whisper: WhisperService,
        emotion_engine: BaseEmotionEngine,
        gemini: GeminiService
    ):
        """
        Initializes the AIService using Dependency Injection.
        """
        self.recorder = recorder
        self.vad = vad
        self.whisper = whisper
        self.emotion_engine = emotion_engine
        self.gemini = gemini

    def process_interaction(self, duration: int = 5, temp_audio_path: str = "temp_interaction.wav") -> PipelineResult:
        """
        Executes the full AI pipeline:
        1. Record audio
        2. Detect speech (short-circuit if silent)
        3. Transcribe audio
        4. Detect emotion
        5. Generate AI response
        
        Args:
            duration (int): Duration of the recording in seconds.
            temp_audio_path (str): File path to save the temporary audio block.
            
        Returns:
            PipelineResult: The unified result containing transcript, emotion, and response.
        """
        start_time = time.time()
        logger.info(f"Starting AI pipeline interaction (duration: {duration}s)")
        
        try:
            # Step 1: Record
            audio_path = self.recorder.record(duration=duration, output_path=temp_audio_path)
            
            # Step 2: VAD
            vad_result = self.vad.detect(audio_path)
            
            if not vad_result["speech_detected"]:
                logger.info("Pipeline aborted: No speech detected.")
                return PipelineResult(
                    speech_detected=False,
                    processing_time=time.time() - start_time
                )
            
            # Step 3: Whisper
            transcript_result = self.whisper.transcribe(audio_path)
            transcript_text = transcript_result.text
            
            # Short-circuit if Whisper returns empty string despite VAD triggering
            if not transcript_text:
                logger.info("Pipeline aborted: Whisper transcribed empty text.")
                return PipelineResult(
                    speech_detected=True,
                    transcript="",
                    processing_time=time.time() - start_time
                )
                
            # Step 4: Emotion Engine
            emotion_result = self.emotion_engine.analyze(
                audio_path=audio_path, 
                transcript=transcript_text, 
                duration=float(duration)
            )
            
            # Step 5: Gemini LLM
            llm_result = self.gemini.chat(
                transcript=transcript_text,
                emotion=emotion_result.emotion,
                level=emotion_result.level
            )
            
            total_time = time.time() - start_time
            logger.info(f"Pipeline completed successfully in {total_time:.2f}s")
            
            # Cleanup temp file
            if os.path.exists(temp_audio_path):
                os.remove(temp_audio_path)
            
            return PipelineResult(
                speech_detected=True,
                transcript=transcript_text,
                emotion=emotion_result.emotion,
                anger_level=emotion_result.level,
                ai_response=llm_result.response,
                processing_time=total_time
            )
            
        except Exception as e:
            logger.error(f"Pipeline execution failed: {e}")
            raise

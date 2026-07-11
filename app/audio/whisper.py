import os
import logging
import time
from faster_whisper import WhisperModel
from app.audio.exceptions import WhisperError
from app.schemas.audio import TranscriptionResult

logger = logging.getLogger(__name__)

class WhisperService:
    """
    Handles speech-to-text transcription using the faster-whisper library.
    """

    def __init__(self):
        """
        Initializes the WhisperService.
        The model is lazy-loaded upon the first transcription request.
        """
        self.model = None
        self.model_name = os.getenv("WHISPER_MODEL", "base")
        self.device = "auto"
        self.compute_type = "default"

    def _load_model(self):
        """
        Loads the faster-whisper model if not already loaded.
        """
        if self.model is None:
            try:
                logger.info(f"Loading Whisper model '{self.model_name}'...")
                self.model = WhisperModel(
                    self.model_name, 
                    device=self.device, 
                    compute_type=self.compute_type
                )
                logger.info("Whisper model loaded successfully.")
            except Exception as e:
                logger.error(f"Failed to load Whisper model: {e}")
                raise WhisperError(f"Failed to load Whisper model: {str(e)}") from e

    def transcribe(self, audio_path: str) -> TranscriptionResult:
        """
        Transcribes the given audio file into text.

        Args:
            audio_path (str): Path to the WAV audio file.

        Returns:
            TranscriptionResult: Structured result containing the transcript and metadata.

        Raises:
            WhisperError: If transcription fails.
        """
        self._load_model()
        
        try:
            logger.info(f"Transcribing audio: {audio_path}")
            start_time = time.time()
            
            segments, info = self.model.transcribe(audio_path, beam_size=5)
            
            # segments is a generator, so we must iterate to actually perform transcription
            text_segments = []
            for segment in segments:
                text_segments.append(segment.text.strip())
            
            full_text = " ".join(text_segments).strip()
            processing_time = time.time() - start_time
            
            logger.info(f"Transcription completed in {processing_time:.2f}s. Language: {info.language}")
            
            return TranscriptionResult(
                text=full_text,
                language=info.language,
                processing_time=processing_time
            )
        except Exception as e:
            logger.error(f"Failed to transcribe audio {audio_path}: {e}")
            raise WhisperError(f"Transcription failed: {str(e)}") from e

import logging
import time
from pathlib import Path

from faster_whisper import WhisperModel

from app.audio.exceptions import WhisperError
from app.core.config import get_settings
from app.schemas.audio import TranscriptionResult

logger = logging.getLogger(__name__)


class WhisperService:
    """
    Handles speech-to-text transcription using the faster-whisper library.
    The model is lazy-loaded on the first transcription request.
    """

    def __init__(self) -> None:
        """
        Initializes the WhisperService. Model is not loaded until first use.
        """
        settings = get_settings()
        self._model: WhisperModel | None = None
        self.model_name: str = settings.whisper_model
        self.device: str = settings.whisper_device
        self.compute_type: str = settings.whisper_compute_type
        self.language: str | None = settings.whisper_language
        self.cpu_threads: int = settings.whisper_cpu_threads
        self.num_workers: int = settings.whisper_num_workers

    @property
    def model(self) -> WhisperModel:
        """Lazy-loads and returns the Whisper model, caching it after first load."""
        if self._model is None:
            try:
                logger.info(f"Loading Whisper model '{self.model_name}'...")
                start = time.perf_counter()
                self._model = WhisperModel(
                    self.model_name,
                    device=self.device,
                    compute_type=self.compute_type,
                    cpu_threads=self.cpu_threads,
                    num_workers=self.num_workers,
                )
                end = time.perf_counter()
                logger.info(f"Whisper model loaded successfully in {end - start:.2f} seconds.")
            except Exception as e:
                logger.error(f"Failed to load Whisper model: {e}")
                raise WhisperError(f"Failed to load Whisper model: {e}") from e
        return self._model

    def transcribe(self, audio_path: str | Path) -> TranscriptionResult:
        """
        Transcribes the given audio file into text.

        Args:
            audio_path (str | Path): Path to the WAV audio file.

        Returns:
            TranscriptionResult: Structured result with transcript and metadata.

        Raises:
            WhisperError: If transcription fails.
        """
        audio_path = Path(audio_path)
        try:
            logger.info(f"Transcribing audio: {audio_path}")
            start_time = time.time()

            start = time.perf_counter()
            segments, info = self.model.transcribe(
                str(audio_path),
                beam_size=1,
                language=self.language,
                vad_filter=True,
                condition_on_previous_text=False,
            )
            logger.info(f"Transcription completed in {time.perf_counter() - start:.2f}s.")
            # segments is a generator — must iterate to perform transcription
            full_text = " ".join(seg.text.strip() for seg in segments).strip()
            processing_time = time.time() - start_time

            return TranscriptionResult(
                text=full_text,
                language=info.language,
                processing_time=processing_time,
            )
        except Exception as e:
            logger.error(f"Failed to transcribe audio {audio_path}: {e}")
            raise WhisperError(f"Transcription failed: {e}") from e

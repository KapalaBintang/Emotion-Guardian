import logging
from pathlib import Path

import torch

from app.audio.exceptions import VADError
from app.core.config import get_settings

logger = logging.getLogger(__name__)


class VoiceActivityDetector:
    """
    Detects voice activity in a WAV audio file using the Silero VAD model.
    """

    def __init__(self) -> None:
        """
        Initializes the VoiceActivityDetector and loads the Silero VAD model.

        Raises:
            VADError: If the model fails to load.
        """
        settings = get_settings()
        self.target_sample_rate: int = settings.sample_rate
        try:
            logger.info("Loading Silero VAD model...")
            self.model, utils = torch.hub.load(
                repo_or_dir="snakers4/silero-vad",
                model="silero_vad",
                force_reload=False,
                trust_repo=True,
            )
            (self.get_speech_timestamps, _, self.read_audio, _, _) = utils
            logger.info("Silero VAD model loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load Silero VAD model: {e}")
            raise VADError(f"Failed to load VAD model: {e}") from e

    def detect(self, audio_path: str | Path, threshold: float = 0.5) -> dict:
        """
        Analyzes an audio file to determine if it contains speech.

        Args:
            audio_path (str | Path): Path to the WAV audio file.
            threshold (float): Confidence threshold for speech detection (0.0–1.0).

        Returns:
            dict: A dictionary with:
                - speech_detected (bool): True if speech is detected.
                - segments (list[dict]): Start/end times (seconds) of detected speech.

        Raises:
            VADError: If processing the audio file fails.
        """
        audio_path = Path(audio_path)
        try:
            logger.info(f"Processing audio for VAD: {audio_path}")

            wav = self.read_audio(str(audio_path), sampling_rate=self.target_sample_rate)

            speech_timestamps = self.get_speech_timestamps(
                wav,
                self.model,
                sampling_rate=self.target_sample_rate,
                threshold=threshold,
            )

            segments = [
                {
                    "start": ts["start"] / self.target_sample_rate,
                    "end": ts["end"] / self.target_sample_rate,
                }
                for ts in speech_timestamps
            ]

            speech_detected = len(segments) > 0
            logger.info(f"Speech detected: {speech_detected}, Segments: {len(segments)}")

            return {"speech_detected": speech_detected, "segments": segments}

        except Exception as e:
            logger.error(f"Failed to process VAD on {audio_path}: {e}")
            raise VADError(f"Failed to process VAD: {e}") from e

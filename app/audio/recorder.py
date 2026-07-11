import logging
from pathlib import Path

import numpy as np
import sounddevice as sd
import soundfile as sf

from app.audio.exceptions import AudioRecordingError
from app.core.config import get_settings

logger = logging.getLogger(__name__)


class AudioRecorder:
    """
    Handles recording audio from the microphone and saving it to a WAV file.
    """

    def __init__(self) -> None:
        """
        Initializes the AudioRecorder from application settings.
        """
        settings = get_settings()
        self.sample_rate: int = settings.sample_rate
        self.channels: int = settings.audio_channels

    def record(self, duration: int, output_path: str | Path) -> Path:
        """
        Records audio from the default microphone and saves it to a WAV file.

        Args:
            duration (int): Duration of the recording in seconds.
            output_path (str | Path): File path to save the recorded WAV file.

        Returns:
            Path: The path to the saved WAV file.

        Raises:
            AudioRecordingError: If recording or saving fails.
        """
        output_path = Path(output_path)
        try:
            logger.info(f"Starting recording for {duration} seconds...")
            recording = sd.rec(
                int(duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype=np.float32,
            )
            sd.wait()
            logger.info("Recording finished.")

            sf.write(str(output_path), recording, self.sample_rate)
            logger.info(f"Audio saved to {output_path}")

            return output_path
        except Exception as e:
            logger.error(f"Failed to record audio: {e}")
            raise AudioRecordingError(f"Failed to record audio: {e}") from e

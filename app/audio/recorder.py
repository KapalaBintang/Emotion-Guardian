import logging
import sounddevice as sd
import soundfile as sf
import numpy as np
from app.audio.exceptions import AudioRecordingError

logger = logging.getLogger(__name__)

class AudioRecorder:
    """
    Handles recording audio from the microphone and saving it to a WAV file.
    """

    def __init__(self, sample_rate: int = 16000, channels: int = 1):
        """
        Initializes the AudioRecorder with specific audio parameters.

        Args:
            sample_rate (int): The sampling rate in Hz. Default is 16000 (required for Whisper & Silero).
            channels (int): Number of audio channels. Default is 1 (Mono).
        """
        self.sample_rate = sample_rate
        self.channels = channels

    def record(self, duration: int, output_path: str) -> str:
        """
        Records audio from the default microphone and saves it to a WAV file.

        Args:
            duration (int): Duration of the recording in seconds.
            output_path (str): File path to save the recorded WAV file.

        Returns:
            str: The path to the saved WAV file.

        Raises:
            AudioRecordingError: If recording or saving fails.
        """
        try:
            logger.info(f"Starting recording for {duration} seconds...")
            recording = sd.rec(
                int(duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype=np.float32
            )
            sd.wait()  # Wait until recording is finished
            logger.info("Recording finished.")
            
            sf.write(output_path, recording, self.sample_rate)
            logger.info(f"Audio saved to {output_path}")
            
            return output_path
        except Exception as e:
            logger.error(f"Failed to record audio: {e}")
            raise AudioRecordingError(f"Failed to record audio: {str(e)}") from e

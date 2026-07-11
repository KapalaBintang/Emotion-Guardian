import logging
import torch
import torchaudio
from app.audio.exceptions import VADError

logger = logging.getLogger(__name__)

class VoiceActivityDetector:
    """
    Detects voice activity in a WAV audio file using the Silero VAD model.
    """

    def __init__(self):
        """
        Initializes the VoiceActivityDetector and loads the Silero VAD model.
        """
        self.target_sample_rate = 16000
        try:
            logger.info("Loading Silero VAD model...")
            self.model, utils = torch.hub.load(
                repo_or_dir='snakers4/silero-vad',
                model='silero_vad',
                force_reload=False,
                trust_repo=True
            )
            (self.get_speech_timestamps, _, self.read_audio, _, _) = utils
            logger.info("Silero VAD model loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load Silero VAD model: {e}")
            raise VADError(f"Failed to load VAD model: {str(e)}") from e

    def detect(self, audio_path: str, threshold: float = 0.5) -> dict:
        """
        Analyzes an audio file to determine if it contains speech and returns speech segments.

        Args:
            audio_path (str): Path to the WAV audio file.
            threshold (float): Confidence threshold for speech detection (0.0 to 1.0).

        Returns:
            dict: A dictionary containing:
                - speech_detected (bool): True if speech is detected.
                - segments (list): List of speech segments with start and end times in seconds.

        Raises:
            VADError: If processing the audio file fails.
        """
        try:
            logger.info(f"Processing audio for VAD: {audio_path}")
            
            # Read and resample audio using the utility provided by silero
            wav = self.read_audio(audio_path, sampling_rate=self.target_sample_rate)
            
            # Get speech timestamps
            speech_timestamps = self.get_speech_timestamps(
                wav, 
                self.model, 
                sampling_rate=self.target_sample_rate,
                threshold=threshold
            )
            
            segments = []
            for ts in speech_timestamps:
                # Convert samples back to seconds
                start_time = ts['start'] / self.target_sample_rate
                end_time = ts['end'] / self.target_sample_rate
                segments.append({"start": start_time, "end": end_time})
            
            speech_detected = len(segments) > 0
            logger.info(f"Speech detected: {speech_detected}, Segments: {len(segments)}")
            
            return {
                "speech_detected": speech_detected,
                "segments": segments
            }
        except Exception as e:
            logger.error(f"Failed to process VAD on {audio_path}: {e}")
            raise VADError(f"Failed to process VAD: {str(e)}") from e

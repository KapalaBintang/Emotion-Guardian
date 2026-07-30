import logging
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

from app.audio.exceptions import VADError
from app.core.config import get_settings

logger = logging.getLogger(__name__)


class VoiceActivityDetector:
    """
    Detects voice activity in a WAV audio file using the Silero VAD model.

    Audio loading is done via soundfile rather than torchaudio to avoid the
    torchaudio >= 2.9 requirement for torchcodec as an audio I/O backend.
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
            # Only unpack get_speech_timestamps — we no longer use read_audio
            # because torchaudio >= 2.9 requires torchcodec for audio I/O.
            (self.get_speech_timestamps, *_) = utils
            logger.info("Silero VAD model loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load Silero VAD model: {e}")
            raise VADError(f"Failed to load VAD model: {e}") from e

    def _load_audio(self, audio_path: Path) -> torch.Tensor:
        """
        Loads a WAV file using soundfile and converts it to a mono float32 Tensor.

        Silero VAD expects a 1-D float32 tensor at the configured sample rate.
        We use soundfile instead of torchaudio.load() to avoid the torchaudio
        >= 2.9 dependency on torchcodec for audio I/O.

        Args:
            audio_path (Path): Path to the WAV file.

        Returns:
            torch.Tensor: 1-D float32 tensor of audio samples.
        """
        data, file_sr = sf.read(str(audio_path), dtype="float32", always_2d=False)

        # Convert stereo → mono by averaging channels
        if data.ndim == 2:
            data = data.mean(axis=1)

        # Warn if sample rate doesn't match — Silero requires the configured rate
        if file_sr != self.target_sample_rate:
            logger.warning(
                f"Audio sample rate {file_sr} Hz does not match target "
                f"{self.target_sample_rate} Hz. VAD accuracy may be affected."
            )

        return torch.from_numpy(data)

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

            wav = self._load_audio(audio_path)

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

    def reset_states(self) -> None:
        """
        Resets the internal state of the Silero VAD model.
        Call this before starting a new streaming session.
        """
        self.model.reset_states()

    def detect_chunk(self, chunk: np.ndarray, threshold: float = 0.5) -> bool:
        """
        Analyzes a small chunk of audio (e.g. 512 samples) for speech.
        
        Args:
            chunk (np.ndarray): 1-D or 2-D float32 numpy array.
            threshold (float): Confidence threshold for speech (0.0-1.0).
            
        Returns:
            bool: True if speech probability is above the threshold.
        """
        # Convert stereo to mono if needed
        if chunk.ndim == 2:
            chunk = chunk.mean(axis=1)
            
        tensor_chunk = torch.from_numpy(chunk).squeeze()
        
        # Silero VAD requires chunks to be a specific length, typically multiple of 512.
        # But it can process small chunks directly.
        try:
            with torch.no_grad():
                prob = self.model(tensor_chunk, self.target_sample_rate).item()
            return prob >= threshold
        except Exception as e:
            logger.error(f"VAD chunk processing failed: {e}")
            return False

"""
Mock audio and transcription services for offline demos and testing.

Intentionally avoids importing torch, torchaudio, sounddevice, or faster-whisper
so mock mode starts fast and runs in headless containers without a microphone.
For demos and testing only.
"""
import itertools
import logging
from pathlib import Path

import numpy as np
import soundfile as sf

from app.schemas.audio import TranscriptionResult

logger = logging.getLogger(__name__)

# Rotating demo scenarios (transcript, synthetic sine amplitude, duration_s)
_DEMO_SCENARIOS: list[tuple[str, float, float]] = [
    ("Halo, hari ini pekerjaanku lancar dan cukup santai.", 0.04, 2.5),
    ("Aduh, bug ini bikin kesel juga ya dari tadi belum ketemu.", 0.14, 2.2),
    ("Stupid bug! I am so angry this keeps failing!", 0.25, 1.8),
    ("FUCKING STUPID BANGSAT ANJING GOBLOK BANGET!!!", 0.50, 1.4),
]


class MockVoiceActivityDetector:
    """Lightweight VAD stub used when AUDIO_INPUT_MODE=mock."""

    def reset_states(self) -> None:
        return None

    def detect(self, audio_path: str | Path, threshold: float = 0.5) -> dict:
        return {"speech_detected": True, "segments": [{"start": 0.0, "end": 2.0}]}

    def detect_chunk(self, chunk: np.ndarray, threshold: float = 0.5) -> bool:
        return True


class MockEndpointDetector:
    """
    Writes a synthetic WAV tone instead of recording from a physical microphone.
    Pairs with MockWhisperService so HeuristicEmotionEngine still exercises real
    RMS volume and WPM calculations.
    """

    def __init__(self, sample_rate: int = 16000) -> None:
        self.sample_rate = sample_rate
        self._cycle = itertools.cycle(_DEMO_SCENARIOS)
        self.last_transcript: str = _DEMO_SCENARIOS[0][0]

    def record(
        self, output_path: str | Path, override_transcript: str | None = None
    ) -> dict[str, float]:
        if override_transcript is not None:
            transcript = override_transcript.strip()
            # Heuristic amplitude estimate so explicit loud/angry text also gets elevated RMS
            upper_ratio = sum(1 for c in transcript if c.isupper()) / max(len(transcript), 1)
            exclamations = transcript.count("!")
            amplitude = min(0.06 + upper_ratio * 0.35 + exclamations * 0.08, 0.55)
            duration = max(1.2, min(len(transcript.split()) / 3.0, 5.0))
        else:
            transcript, amplitude, duration = next(self._cycle)

        self.last_transcript = transcript
        output_path = Path(output_path)

        t = np.linspace(0, duration, int(self.sample_rate * duration), endpoint=False)
        audio = (np.sin(2 * np.pi * 440 * t) * amplitude).astype(np.float32)
        sf.write(str(output_path), audio, self.sample_rate)

        logger.info(
            "mock_audio_generated duration_s=%.2f amplitude=%.2f path=%s",
            duration,
            amplitude,
            output_path.name,
        )
        return {
            "Waiting for speech": 0.01,
            "Speech duration": duration,
            "Silence duration": 0.0,
            "Recording duration": duration,
            "Endpoint latency": 0.01,
        }


class MockWhisperService:
    """Returns the mock scenario transcript without loading faster-whisper."""

    def __init__(self, endpoint_detector: MockEndpointDetector) -> None:
        self._detector = endpoint_detector

    def transcribe(self, audio_path: str | Path) -> TranscriptionResult:
        return TranscriptionResult(
            text=self._detector.last_transcript,
            language="mock",
            processing_time=0.01,
        )

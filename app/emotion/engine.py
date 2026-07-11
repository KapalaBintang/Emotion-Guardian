import logging
import string
from pathlib import Path

import numpy as np
import soundfile as sf

from app.emotion.base import BaseEmotionEngine
from app.emotion.exceptions import EmotionDetectionError
from app.schemas.emotion import EmotionResult

logger = logging.getLogger(__name__)


class HeuristicEmotionEngine(BaseEmotionEngine):
    """
    A deterministic Emotion Engine calculating anger levels based on:
    - Audio volume (RMS amplitude)
    - Speaking speed (Words Per Minute)
    - Punctuation and casing (exclamations, all-caps words)
    - Keyword analysis (predefined anger lexicon)
    """

    def __init__(self) -> None:
        self.angry_keywords: frozenset[str] = frozenset(
            {"hate", "stupid", "angry", "furious", "annoying", "fuck", "shit", "damn", "idiot", "mad"}
        )
        self.weights: dict[str, float] = {
            "volume": 0.35,
            "keywords": 0.35,
            "punctuation": 0.15,
            "speed": 0.15,
        }

    def _analyze_volume(self, audio_path: Path) -> float:
        """Returns a score from 0.0 to 1.0 based on RMS volume."""
        try:
            data, _ = sf.read(str(audio_path))
            if len(data) == 0:
                return 0.0

            if len(data.shape) > 1:
                data = np.mean(data, axis=1)

            rms = float(np.sqrt(np.mean(data**2)))
            # Normalize: typical voice RMS 0.05–0.2, cap at 0.3
            return min(rms / 0.3, 1.0)
        except Exception as e:
            logger.warning(f"Failed to analyze volume from {audio_path}: {e}")
            return 0.0

    def _analyze_speed(self, transcript: str, duration: float) -> float:
        """Returns a score from 0.0 to 1.0 based on Words Per Minute."""
        if duration <= 0 or not transcript:
            return 0.0
        wpm = (len(transcript.split()) / duration) * 60
        # Average ~150 WPM; >200 WPM is elevated
        return min(max((wpm - 150) / 100.0, 0.0), 1.0)

    def _analyze_punctuation(self, transcript: str) -> float:
        """Returns a score from 0.0 to 1.0 based on aggressive punctuation and casing."""
        if not transcript:
            return 0.0

        words = transcript.split()
        if not words:
            return 0.0

        exclamation_count = transcript.count("!")
        upper_words = sum(
            1 for w in words if w.isupper() and len(w.strip(string.punctuation)) > 1
        )

        return min((exclamation_count * 0.3) + (upper_words * 0.3), 1.0)

    def _analyze_keywords(self, transcript: str) -> float:
        """Returns a score from 0.0 to 1.0 based on angry keyword matches."""
        if not transcript:
            return 0.0

        words = {w.strip(string.punctuation).lower() for w in transcript.split()}
        matches = len(self.angry_keywords & words)
        return min(matches * 0.5, 1.0)

    def analyze(self, audio_path: str | Path, transcript: str, duration: float) -> EmotionResult:
        """
        Analyzes audio and text to determine the emotion and anger level.

        Args:
            audio_path (str | Path): Path to the WAV audio file.
            transcript (str): Transcribed text from the audio.
            duration (float): Duration of the audio in seconds.

        Returns:
            EmotionResult: Structured result of the emotion analysis.

        Raises:
            EmotionDetectionError: If analysis fails.
        """
        audio_path = Path(audio_path)
        try:
            vol_score = self._analyze_volume(audio_path)
            speed_score = self._analyze_speed(transcript, duration)
            punct_score = self._analyze_punctuation(transcript)
            kw_score = self._analyze_keywords(transcript)

            final_score = (
                vol_score * self.weights["volume"]
                + kw_score * self.weights["keywords"]
                + punct_score * self.weights["punctuation"]
                + speed_score * self.weights["speed"]
            )

            level = max(1, min(5, int(round(final_score * 4)) + 1))

            # Confidence scales with audio duration; max base 0.9 at >=3s
            confidence = min(duration / 3.0, 1.0) * 0.9
            if final_score > 0.6:
                confidence = min(confidence + 0.1, 1.0)
            confidence = max(confidence, 0.1)

            emotion = "anger" if level >= 3 else "neutral"

            logger.info(
                f"Emotion scores — Volume: {vol_score:.2f}, Speed: {speed_score:.2f}, "
                f"Punct: {punct_score:.2f}, Keywords: {kw_score:.2f}"
            )
            logger.info(
                f"Emotion result — Score: {final_score:.2f}, Level: {level}, "
                f"Emotion: {emotion}, Confidence: {confidence:.2f}"
            )

            return EmotionResult(emotion=emotion, confidence=confidence, level=level)

        except Exception as e:
            logger.error(f"Emotion analysis failed: {e}")
            raise EmotionDetectionError(f"Emotion analysis failed: {e}") from e

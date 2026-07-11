import logging
import soundfile as sf
import numpy as np
import string
from app.emotion.base import BaseEmotionEngine
from app.schemas.emotion import EmotionResult
from app.emotion.exceptions import EmotionDetectionError

logger = logging.getLogger(__name__)

class HeuristicEmotionEngine(BaseEmotionEngine):
    """
    A deterministic Emotion Engine calculating anger levels based on:
    - Keywords
    - Punctuation
    - Speaking Speed
    - Audio Volume
    """

    def __init__(self):
        self.angry_keywords = {"hate", "stupid", "angry", "furious", "annoying", "fuck", "shit", "damn", "idiot", "mad"}
        self.weights = {
            "volume": 0.35,
            "keywords": 0.35,
            "punctuation": 0.15,
            "speed": 0.15
        }

    def _analyze_volume(self, audio_path: str) -> float:
        """Returns a score from 0.0 to 1.0 based on RMS volume."""
        try:
            data, samplerate = sf.read(audio_path)
            if len(data) == 0:
                return 0.0
            
            # If stereo, average the channels
            if len(data.shape) > 1:
                data = np.mean(data, axis=1)
                
            rms = np.sqrt(np.mean(data**2))
            # Normalize: typical voice RMS might be around 0.05 - 0.2
            # We cap at 0.3 for mapping
            normalized = min(rms / 0.3, 1.0)
            return normalized
        except Exception as e:
            logger.warning(f"Failed to analyze volume: {e}")
            return 0.0

    def _analyze_speed(self, transcript: str, duration: float) -> float:
        """Returns a score from 0.0 to 1.0 based on Words Per Minute."""
        if duration <= 0:
            return 0.0
        words = transcript.split()
        wpm = (len(words) / duration) * 60
        # Average speaking speed is ~150 WPM. > 200 is fast.
        normalized = min(max((wpm - 150) / 100.0, 0.0), 1.0)
        return normalized

    def _analyze_punctuation(self, transcript: str) -> float:
        """Returns a score from 0.0 to 1.0 based on aggressive punctuation and casing."""
        if not transcript:
            return 0.0
        
        words = transcript.split()
        if not words:
            return 0.0
            
        exclamation_count = transcript.count("!")
        upper_words = sum(1 for w in words if w.isupper() and len(w.strip(string.punctuation)) > 1)
        
        # Max out score if there are >2 exclamations or >2 upper words
        score = (exclamation_count * 0.3) + (upper_words * 0.3)
        return min(score, 1.0)

    def _analyze_keywords(self, transcript: str) -> float:
        """Returns a score from 0.0 to 1.0 based on angry keywords."""
        if not transcript:
            return 0.0
            
        words = set(w.strip(string.punctuation).lower() for w in transcript.split())
        matches = len(self.angry_keywords.intersection(words))
        
        # Max out at 2 angry keywords
        return min(matches * 0.5, 1.0)

    def analyze(self, audio_path: str, transcript: str, duration: float) -> EmotionResult:
        try:
            vol_score = self._analyze_volume(audio_path)
            speed_score = self._analyze_speed(transcript, duration)
            punct_score = self._analyze_punctuation(transcript)
            kw_score = self._analyze_keywords(transcript)

            final_score = (
                (vol_score * self.weights["volume"]) +
                (kw_score * self.weights["keywords"]) +
                (punct_score * self.weights["punctuation"]) +
                (speed_score * self.weights["speed"])
            )

            # Map to discrete level 1-5
            level = max(1, min(5, int(round(final_score * 4)) + 1))
            
            # Confidence heuristics based on length
            confidence = min((duration / 3.0), 1.0) * 0.9 # Max base confidence 0.9 if >=3s audio
            if final_score > 0.6:
                confidence += 0.1 # High activation implies clearer signal

            confidence = min(max(confidence, 0.1), 1.0)
            
            emotion = "anger" if level >= 3 else "neutral"

            logger.info(f"Emotion Analysis: Volume={vol_score:.2f}, Speed={speed_score:.2f}, Punct={punct_score:.2f}, KW={kw_score:.2f}")
            logger.info(f"Final Score: {final_score:.2f}, Level: {level}, Emotion: {emotion}, Confidence: {confidence:.2f}")

            return EmotionResult(
                emotion=emotion,
                confidence=confidence,
                level=level
            )

        except Exception as e:
            logger.error(f"Emotion analysis failed: {e}")
            raise EmotionDetectionError(f"Emotion analysis failed: {str(e)}") from e

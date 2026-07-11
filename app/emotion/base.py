from abc import ABC, abstractmethod
from app.schemas.emotion import EmotionResult

class BaseEmotionEngine(ABC):
    """
    Abstract Base Class for Emotion Engines.
    Ensures that any future ML models conform to this interface.
    """
    
    @abstractmethod
    def analyze(self, audio_path: str, transcript: str, duration: float) -> EmotionResult:
        """
        Analyzes audio and text to determine the emotion and anger level.

        Args:
            audio_path (str): Path to the WAV audio file.
            transcript (str): Transcribed text from the audio.
            duration (float): Duration of the audio in seconds.

        Returns:
            EmotionResult: Structured result of the emotion analysis.
        """
        pass

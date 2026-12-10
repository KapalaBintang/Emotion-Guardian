from pydantic import BaseModel


class EmotionResult(BaseModel):
    """
    Structured object representing the result of emotion detection.
    """
    emotion: str
    confidence: float
    level: int

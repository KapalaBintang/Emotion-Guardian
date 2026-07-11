from pydantic import BaseModel
from typing import Optional

class PipelineResult(BaseModel):
    """
    Structured object representing the final result of the AI Pipeline execution.
    """
    speech_detected: bool
    transcript: Optional[str] = None
    emotion: Optional[str] = None
    anger_level: Optional[int] = None
    ai_response: Optional[str] = None
    processing_time: float

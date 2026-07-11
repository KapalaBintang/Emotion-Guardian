from pydantic import BaseModel


class PipelineResult(BaseModel):
    """Structured object representing the final result of the AI Pipeline execution."""

    speech_detected: bool
    transcript: str | None = None
    emotion: str | None = None
    anger_level: int | None = None
    ai_response: str | None = None
    processing_time: float

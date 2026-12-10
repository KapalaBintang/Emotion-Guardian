from pydantic import BaseModel


class TranscriptionResult(BaseModel):
    """
    Structured object representing the result of speech-to-text transcription.
    """
    text: str
    language: str
    processing_time: float

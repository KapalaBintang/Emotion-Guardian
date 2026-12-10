import uuid

from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.schemas.pipeline import PipelineResult


class InteractionRequest(BaseModel):
    """Request body for the /interact endpoint."""

    duration: int = Field(
        default=5,
        ge=1,
        le=30,
        description="Duration to record in seconds (1–30).",
    )
    user_id: uuid.UUID = Field(
        default_factory=lambda: get_settings().default_user_id,
        description="Identifier for the user initiating the interaction.",
    )
    transcript: str | None = Field(
        default=None,
        max_length=500,
        description="Optional mock transcript override (used only when AUDIO_INPUT_MODE=mock).",
    )


class InteractionResponse(BaseModel):
    """Successful response envelope for the /interact endpoint."""

    status: str
    data: PipelineResult


class ErrorResponse(BaseModel):
    """Structured error response body."""

    detail: str

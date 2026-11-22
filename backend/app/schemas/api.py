import uuid
from pydantic import BaseModel, Field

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
        default_factory=lambda: uuid.UUID("1be481c6-b6c9-450b-870e-cf03fba9123f"),
        description="Identifier for the user initiating the interaction.",
    )


class InteractionResponse(BaseModel):
    """Successful response envelope for the /interact endpoint."""

    status: str
    data: PipelineResult


class ErrorResponse(BaseModel):
    """Structured error response body."""

    detail: str

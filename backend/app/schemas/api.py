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
    username: str = Field(
        default="default",
        min_length=1,
        max_length=64,
        description="Identifier for the user initiating the interaction.",
    )


class InteractionResponse(BaseModel):
    """Successful response envelope for the /interact endpoint."""

    status: str
    data: PipelineResult


class ErrorResponse(BaseModel):
    """Structured error response body."""

    detail: str

from pydantic import BaseModel, Field
from typing import Optional
from app.schemas.pipeline import PipelineResult

class InteractionRequest(BaseModel):
    duration: int = Field(default=5, ge=1, le=30, description="Duration to record in seconds")

class InteractionResponse(BaseModel):
    status: str
    data: PipelineResult

class ErrorResponse(BaseModel):
    detail: str

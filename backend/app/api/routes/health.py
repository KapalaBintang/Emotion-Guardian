from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    mock_mode: bool = False
    llm_provider: str = "openrouter"
    audio_input_mode: str = "microphone"


@router.get("/health", response_model=HealthResponse, summary="Health Check")
def health_check() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        mock_mode=settings.is_mock_mode,
        llm_provider=settings.llm_provider,
        audio_input_mode=settings.audio_input_mode,
    )

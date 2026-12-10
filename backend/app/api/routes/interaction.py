import logging

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_ai_service, get_memory_service
from app.core.config import get_settings
from app.schemas.api import InteractionRequest, InteractionResponse
from app.services.ai import AIService
from app.services.memory import MemoryService

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post(
    "/interact",
    response_model=InteractionResponse,
    summary="Process an AI interaction",
    description=(
        "Records audio from the microphone for the specified duration (or generates "
        "synthetic audio when AUDIO_INPUT_MODE=mock), processes it through the full AI "
        "pipeline, and returns the synthesized response. All interactions where speech "
        "is detected are persisted to the database."
    ),
)
async def process_interaction(
    request: InteractionRequest,
    ai_service: AIService = Depends(get_ai_service),
    memory_service: MemoryService = Depends(get_memory_service),
) -> InteractionResponse:
    logger.info(f"POST /interact — duration={request.duration}s, user_id={request.user_id}")

    settings = get_settings()
    if request.transcript is not None:
        if settings.audio_input_mode != "mock":
            raise HTTPException(
                status_code=400,
                detail="The 'transcript' override is only allowed when AUDIO_INPUT_MODE=mock.",
            )
        result = await ai_service.process_interaction(
            duration=request.duration,
            user_id=request.user_id,
            memory_service=memory_service,
            mock_transcript=request.transcript,
        )
    else:
        result = await ai_service.process_interaction(
            duration=request.duration,
            user_id=request.user_id,
            memory_service=memory_service,
        )

    return InteractionResponse(status="success", data=result)

import logging

from fastapi import APIRouter, Depends

from app.api.dependencies import get_ai_service, get_memory_service
from app.schemas.api import ErrorResponse, InteractionRequest, InteractionResponse
from app.services.ai import AIService
from app.services.memory import MemoryService

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post(
    "/interact",
    response_model=InteractionResponse,
    responses={500: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
    summary="Process an AI interaction",
    description=(
        "Records audio from the microphone for the specified duration, "
        "processes it through the full AI pipeline, and returns the synthesized response. "
        "All interactions where speech is detected are persisted to the database."
    ),
)
async def process_interaction(
    request: InteractionRequest,
    ai_service: AIService = Depends(get_ai_service),
    memory_service: MemoryService = Depends(get_memory_service),
) -> InteractionResponse:
    logger.info(f"POST /interact — duration={request.duration}s, user={request.username!r}")

    result = ai_service.process_interaction(duration=request.duration)

    # Persist to DB only when there is a real interaction to record
    if result.speech_detected and result.transcript:
        user = await memory_service.get_or_create_user(request.username)
        conversation = await memory_service.get_active_conversation(user.id)
        await memory_service.log_interaction(
            conversation_id=conversation.id,
            user_text=result.transcript,
            ai_text=result.ai_response or "",
            emotion_label=result.emotion or "unknown",
            anger_level=result.anger_level or 0,
        )
        logger.info(
            f"Interaction persisted — user={request.username!r}, "
            f"conversation={conversation.id}, emotion={result.emotion}, "
            f"anger_level={result.anger_level}"
        )

    return InteractionResponse(status="success", data=result)

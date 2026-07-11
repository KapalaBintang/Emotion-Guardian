import logging

from fastapi import APIRouter, Depends

from app.api.dependencies import get_ai_service
from app.schemas.api import ErrorResponse, InteractionRequest, InteractionResponse
from app.services.ai import AIService

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post(
    "/interact",
    response_model=InteractionResponse,
    responses={500: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
    summary="Process an AI interaction",
    description=(
        "Records audio from the microphone for the specified duration, "
        "processes it through the full AI pipeline, and returns the synthesized response."
    ),
)
def process_interaction(
    request: InteractionRequest,
    ai_service: AIService = Depends(get_ai_service),
) -> InteractionResponse:
    logger.info(f"POST /interact — duration={request.duration}s")
    result = ai_service.process_interaction(duration=request.duration)
    return InteractionResponse(status="success", data=result)

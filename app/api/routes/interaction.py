from fastapi import APIRouter, Depends, HTTPException
import logging
from app.schemas.api import InteractionRequest, InteractionResponse, ErrorResponse
from app.services.ai import AIService
from app.api.dependencies import get_ai_service

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post(
    "/interact", 
    response_model=InteractionResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Process an AI interaction",
    description="Records audio from the microphone, processes it through the pipeline, and returns the synthesized response."
)
def process_interaction(request: InteractionRequest, ai_service: AIService = Depends(get_ai_service)):
    try:
        logger.info(f"API Request: /interact (duration={request.duration})")
        
        result = ai_service.process_interaction(duration=request.duration)
        
        return InteractionResponse(
            status="success",
            data=result
        )
    except Exception as e:
        logger.error(f"Interaction route failed: {e}")
        # Global exception handler will catch it, but we can also raise HTTPException if needed
        raise

import logging
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from app.utils.logger import setup_logger

load_dotenv()
logger = setup_logger(__name__)

from app.api.routes import health, interaction
from app.llm.exceptions import LLMRateLimitError, LLMError
from app.audio.exceptions import AudioError
from app.emotion.exceptions import EmotionDetectionError
from app.schemas.api import ErrorResponse

app = FastAPI(
    title="Emotion Guardian API",
    description="AI-powered IoT assistant to regulate anger in real time",
    version="0.1.0"
)

# Exception Handlers
@app.exception_handler(LLMRateLimitError)
async def llm_rate_limit_handler(request: Request, exc: LLMRateLimitError):
    logger.error(f"Rate Limit Error: {exc}")
    return JSONResponse(
        status_code=503,
        content=ErrorResponse(detail=str(exc)).model_dump()
    )

@app.exception_handler(LLMError)
async def llm_error_handler(request: Request, exc: LLMError):
    logger.error(f"LLM Error: {exc}")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(detail=str(exc)).model_dump()
    )

@app.exception_handler(AudioError)
async def audio_error_handler(request: Request, exc: AudioError):
    logger.error(f"Audio Error: {exc}")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(detail=str(exc)).model_dump()
    )

@app.exception_handler(EmotionDetectionError)
async def emotion_error_handler(request: Request, exc: EmotionDetectionError):
    logger.error(f"Emotion Engine Error: {exc}")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(detail=str(exc)).model_dump()
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled Exception: {exc}")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(detail="Internal server error.").model_dump()
    )

# Routers
app.include_router(health.router, tags=["Health"])
app.include_router(interaction.router, prefix="/api/v1", tags=["Interaction"])

@app.on_event("startup")
async def startup_event():
    logger.info("Starting Emotion Guardian API")

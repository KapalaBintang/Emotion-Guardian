from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import health, interaction, dashboard
from app.audio.exceptions import AudioError
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.emotion.exceptions import EmotionDetectionError
from app.llm.exceptions import LLMError, LLMRateLimitError
from app.mqtt.client import MQTTClient
from app.mqtt.subscriber import Subscriber
from app.schemas.api import ErrorResponse
from app.services.memory import MemoryService
from app.utils.logger import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Configure logging and run startup tasks before accepting requests."""
    setup_logging()
    import logging

    logger = logging.getLogger(__name__)
    settings = get_settings()
    logger.info("Starting Emotion Guardian API")

    if settings.is_mock_mode:
        logger.warning(
            "========================================================================\n"
            "  MOCK MODE ACTIVE (llm_provider=%s, audio_input_mode=%s)\n"
            "  For demos and automated testing only — not for production use.\n"
            "========================================================================",
            settings.llm_provider,
            settings.audio_input_mode,
        )

    # Auto-seed the configured default user idempotently so fresh clones work immediately
    try:
        async with AsyncSessionLocal() as session:
            memory_service = MemoryService(session)
            await memory_service.ensure_user(
                user_id=settings.default_user_id,
                name=settings.default_user_name,
            )
            logger.info("Default user ensured: id=%s", settings.default_user_id)
    except Exception as e:
        logger.warning("Skipped default user seeding (database may not be reachable): %s", e)

    # Initialise MQTT — subscriber registers callbacks before the client connects
    Subscriber()
    mqtt_client = MQTTClient.get_instance()
    await mqtt_client.start()

    yield

    logger.info("Shutting down Emotion Guardian API")
    await mqtt_client.stop()


app = FastAPI(
    title="Emotion Guardian API",
    description="AI-powered IoT assistant to regulate anger in real time",
    version="0.1.0",
    lifespan=lifespan,
)

_settings = get_settings()
_cors_origins = _settings.cors_origins_list

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=_cors_origins != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Exception Handlers ────────────────────────────────────────────────────────

def _error_response(status_code: int, message: str) -> JSONResponse:
    """Builds a standardised JSON error response."""
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(detail=message).model_dump(),
    )


@app.exception_handler(LLMRateLimitError)
async def llm_rate_limit_handler(request: Request, exc: LLMRateLimitError) -> JSONResponse:
    import logging
    logging.getLogger(__name__).error(f"Rate limit error: {exc}")
    return _error_response(503, str(exc))


@app.exception_handler(LLMError)
async def llm_error_handler(request: Request, exc: LLMError) -> JSONResponse:
    import logging
    logging.getLogger(__name__).error(f"LLM error: {exc}")
    return _error_response(500, str(exc))


@app.exception_handler(AudioError)
async def audio_error_handler(request: Request, exc: AudioError) -> JSONResponse:
    import logging
    logging.getLogger(__name__).error(f"Audio error: {exc}")
    return _error_response(500, str(exc))


@app.exception_handler(EmotionDetectionError)
async def emotion_error_handler(request: Request, exc: EmotionDetectionError) -> JSONResponse:
    import logging
    logging.getLogger(__name__).error(f"Emotion engine error: {exc}")
    return _error_response(500, str(exc))


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    import logging
    logging.getLogger(__name__).error(f"Unhandled exception: {exc}", exc_info=True)
    return _error_response(500, "Internal server error.")


# ── Routers ───────────────────────────────────────────────────────────────────

app.include_router(health.router, tags=["Health"])
app.include_router(interaction.router, prefix="/api/v1", tags=["Interaction"])
app.include_router(dashboard.router, prefix="/api/v1", tags=["Dashboard"])

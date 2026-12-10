"""
Unit tests for offline mock modes, health mock reporting, default user seeding,
and JSON structured logging.
"""
import json
import logging
import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_ai_service
from app.audio.mock import MockEndpointDetector, MockVoiceActivityDetector, MockWhisperService
from app.emotion.engine import HeuristicEmotionEngine
from app.llm.mock import MockLLMService
from app.models.user import User
from app.services.ai import AIService
from app.services.decision import DecisionEngine
from app.services.memory import MemoryService
from main import app


class TestMockModes:

    def test_get_ai_service_in_mock_mode_does_not_load_ml_models(self, mocker):
        """Mock mode must NOT instantiate VoiceActivityDetector, WhisperService, or OpenRouterService."""
        get_ai_service.cache_clear()
        mock_settings = MagicMock()
        mock_settings.audio_input_mode = "mock"
        mock_settings.llm_provider = "mock"
        mock_settings.sample_rate = 16000
        mocker.patch("app.api.dependencies.get_settings", return_value=mock_settings)
        mocker.patch("app.api.dependencies.MQTTService", return_value=MagicMock())

        # Fail immediately if real torch.hub.load or ChatOpenAI were ever invoked
        mocker.patch("torch.hub.load", side_effect=AssertionError("torch must not load in mock mode"))

        try:
            service = get_ai_service()
            assert isinstance(service.endpoint_detector, MockEndpointDetector)
            assert isinstance(service.vad, MockVoiceActivityDetector)
            assert isinstance(service.whisper, MockWhisperService)
            assert isinstance(service.llm, MockLLMService)
        finally:
            get_ai_service.cache_clear()

    @pytest.mark.asyncio
    async def test_mock_pipeline_end_to_end_with_override_transcript(self, tmp_path):
        detector = MockEndpointDetector()
        vad = MockVoiceActivityDetector()
        whisper = MockWhisperService(detector)
        llm = MockLLMService()
        service = AIService(
            endpoint_detector=detector,
            vad=vad,
            whisper=whisper,
            emotion_engine=HeuristicEmotionEngine(),
            decision_engine=DecisionEngine(),
            llm=llm,
            mqtt_service=None,
        )

        uid = uuid.uuid4()
        mem = MagicMock()
        mem.get_user_by_id = AsyncMock(return_value=MagicMock(id=uid))
        mem.get_active_conversation = AsyncMock(return_value=MagicMock(id=uuid.uuid4()))
        mem.get_conversation_history = AsyncMock(return_value=[])
        mem.log_interaction = AsyncMock()

        result = await service.process_interaction(
            duration=3,
            user_id=uid,
            memory_service=mem,
            temp_audio_path=tmp_path / "mock.wav",
            mock_transcript="Hello, everything is going smoothly today.",
        )

        assert result.speech_detected is True
        assert result.anger_level == 1
        assert result.ai_response is not None and result.ai_response.startswith("[MOCK]")
        assert not (tmp_path / "mock.wav").exists()

    def test_health_exposes_mock_mode_flags(self, mocker):
        mock_settings = MagicMock()
        mock_settings.is_mock_mode = True
        mock_settings.llm_provider = "mock"
        mock_settings.audio_input_mode = "mock"
        mocker.patch("app.api.routes.health.get_settings", return_value=mock_settings)

        client = TestClient(app)
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json() == {
            "status": "ok",
            "mock_mode": True,
            "llm_provider": "mock",
            "audio_input_mode": "mock",
        }


class TestDefaultUserSeeding:

    @pytest.mark.asyncio
    async def test_ensure_user_creates_when_missing(self):
        session = AsyncMock()
        service = MemoryService(session)
        service.user_repo = MagicMock()
        service.user_repo.get_by_id = AsyncMock(return_value=None)

        uid = uuid.uuid4()
        user = await service.ensure_user(uid, "default")

        assert user.id == uid
        assert user.name == "default"
        service.user_repo.add.assert_called_once()
        session.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_ensure_user_is_idempotent_when_exists(self):
        session = AsyncMock()
        service = MemoryService(session)
        uid = uuid.uuid4()
        existing = User(id=uid, name="default")
        service.user_repo = MagicMock()
        service.user_repo.get_by_id = AsyncMock(return_value=existing)

        user = await service.ensure_user(uid, "default")

        assert user is existing
        service.user_repo.add.assert_not_called()
        session.commit.assert_not_awaited()


def test_setup_logging_json_format(mocker):
    mocker.patch(
        "app.utils.logger.get_settings",
        return_value=MagicMock(log_level="INFO", log_format="json"),
    )
    from app.utils.logger import _JsonFormatter, setup_logging

    setup_logging()
    formatter = _JsonFormatter()
    record = logging.LogRecord(
        name="test.logger",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="hello structured",
        args=(),
        exc_info=None,
    )
    parsed = json.loads(formatter.format(record))
    assert parsed["level"] == "INFO"
    assert parsed["message"] == "hello structured"

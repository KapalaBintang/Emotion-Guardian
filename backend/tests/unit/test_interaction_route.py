"""
Unit tests for the /api/v1/interact route.
"""
import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.schemas.decision import DecisionResult
from app.schemas.pipeline import PipelineResult


def _make_decision(system_action: str = "proceed_to_llm") -> DecisionResult:
    return DecisionResult(
        warning_level=0,
        punishment_type="none",
        reward_type="none",
        system_action=system_action,
        system_message=None,
        reasoning="Test",
    )


def _make_full_result(**overrides) -> PipelineResult:
    defaults = dict(
        speech_detected=True,
        transcript="I am really angry",
        emotion="anger",
        anger_level=3,
        ai_response="Take a breath.",
        decision=_make_decision(),
        processing_time=1.0,
    )
    defaults.update(overrides)
    return PipelineResult(**defaults)


@pytest.fixture()
def mock_ai_service():
    service = MagicMock()
    service.process_interaction = AsyncMock(return_value=_make_full_result())
    return service


@pytest.fixture()
def mock_memory_service():
    return MagicMock()


@pytest.fixture()
def client(mock_ai_service, mock_memory_service):
    from app.api.dependencies import get_ai_service, get_memory_service
    from main import app

    app.dependency_overrides[get_ai_service] = lambda: mock_ai_service
    app.dependency_overrides[get_memory_service] = lambda: mock_memory_service
    yield TestClient(app)
    app.dependency_overrides.clear()


class TestInteractionRoute:

    def test_explicit_user_id_forwarded_to_ai_service(
        self, client, mock_ai_service, mock_memory_service
    ):
        uid = uuid.uuid4()
        response = client.post(
            "/api/v1/interact",
            json={"duration": 3, "user_id": str(uid)},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["data"]["transcript"] == "I am really angry"

        mock_ai_service.process_interaction.assert_awaited_once_with(
            duration=3,
            user_id=uid,
            memory_service=mock_memory_service,
        )

    def test_omitted_user_id_uses_configured_default(
        self, client, mock_ai_service, mock_memory_service
    ):
        response = client.post("/api/v1/interact", json={"duration": 4})

        assert response.status_code == 200
        mock_ai_service.process_interaction.assert_awaited_once_with(
            duration=4,
            user_id=get_settings().default_user_id,
            memory_service=mock_memory_service,
        )

    def test_invalid_uuid_returns_422(self, client):
        response = client.post(
            "/api/v1/interact",
            json={"duration": 3, "user_id": "not-a-uuid"},
        )
        assert response.status_code == 422

    def test_no_speech_returns_200(self, client, mock_ai_service):
        mock_ai_service.process_interaction.return_value = PipelineResult(
            speech_detected=False,
            processing_time=0.5,
        )

        response = client.post("/api/v1/interact", json={"duration": 3})
        assert response.status_code == 200
        assert response.json()["data"]["speech_detected"] is False

    def test_block_llm_result_returned(self, client, mock_ai_service):
        mock_ai_service.process_interaction.return_value = _make_full_result(
            anger_level=5,
            ai_response="Your anger level is too high.",
            decision=_make_decision(system_action="block_llm"),
        )

        response = client.post("/api/v1/interact", json={"duration": 3})
        assert response.status_code == 200
        assert response.json()["data"]["decision"]["system_action"] == "block_llm"

    def test_transcript_override_rejected_when_not_in_mock_mode(
        self, mocker, client, mock_ai_service
    ):
        mock_settings = MagicMock(
            audio_input_mode="microphone",
            default_user_id=get_settings().default_user_id,
        )
        mocker.patch("app.api.routes.interaction.get_settings", return_value=mock_settings)

        response = client.post(
            "/api/v1/interact",
            json={"duration": 3, "transcript": "Injected text"},
        )

        assert response.status_code == 400
        assert "AUDIO_INPUT_MODE=mock" in response.json()["detail"]
        mock_ai_service.process_interaction.assert_not_awaited()

    def test_transcript_override_allowed_in_mock_mode(
        self, mocker, client, mock_ai_service, mock_memory_service
    ):
        uid = get_settings().default_user_id
        mock_settings = MagicMock(
            audio_input_mode="mock",
            default_user_id=uid,
        )
        mocker.patch("app.api.routes.interaction.get_settings", return_value=mock_settings)

        response = client.post(
            "/api/v1/interact",
            json={"duration": 3, "transcript": "Mock utterance"},
        )

        assert response.status_code == 200
        mock_ai_service.process_interaction.assert_awaited_once_with(
            duration=3,
            user_id=uid,
            memory_service=mock_memory_service,
            mock_transcript="Mock utterance",
        )

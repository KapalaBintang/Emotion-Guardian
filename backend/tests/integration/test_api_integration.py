"""
Integration tests for the REST API.

Tests the complete HTTP request/response cycle using FastAPI's TestClient.
All business logic is mocked via dependency_overrides.
"""
import os
from unittest.mock import ANY

import pytest
import uuid

os.environ.setdefault("OPENROUTER_API_KEY", "fake_api_key_for_testing")

from fastapi.testclient import TestClient  # noqa: E402

from app.api.dependencies import get_ai_service  # noqa: E402
from app.schemas.pipeline import PipelineResult  # noqa: E402
from main import app  # noqa: E402

client = TestClient(app)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture()
def mock_ai_service(mocker):
    """Returns a MagicMock AIService registered as a dependency override."""
    mock = mocker.MagicMock()
    mock.process_interaction = mocker.AsyncMock()
    app.dependency_overrides[get_ai_service] = lambda: mock
    yield mock
    app.dependency_overrides.clear()


def _make_result(**kwargs) -> PipelineResult:
    defaults = dict(
        speech_detected=True,
        transcript="I am furious",
        emotion="anger",
        anger_level=4,
        ai_response="Take a breath.",
        processing_time=1.2,
    )
    defaults.update(kwargs)
    return PipelineResult(**defaults)


# ── Health ────────────────────────────────────────────────────────────────────

class TestHealthEndpoint:

    def test_returns_200(self):
        resp = client.get("/health")
        assert resp.status_code == 200

    def test_returns_ok_status(self):
        resp = client.get("/health")
        assert resp.json() == {"status": "ok"}

    def test_content_type_is_json(self):
        resp = client.get("/health")
        assert "application/json" in resp.headers["content-type"]


# ── POST /api/v1/interact — Success ───────────────────────────────────────────

class TestInteractEndpointSuccess:

    def test_returns_200_on_speech(self, mock_ai_service):
        mock_ai_service.process_interaction.return_value = _make_result()
        resp = client.post("/api/v1/interact", json={"duration": 3, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert resp.status_code == 200

    def test_response_status_field_is_success(self, mock_ai_service):
        mock_ai_service.process_interaction.return_value = _make_result()
        resp = client.post("/api/v1/interact", json={"duration": 3, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert resp.json()["status"] == "success"

    def test_response_data_contains_transcript(self, mock_ai_service):
        mock_ai_service.process_interaction.return_value = _make_result(transcript="hello")
        resp = client.post("/api/v1/interact", json={"duration": 3, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert resp.json()["data"]["transcript"] == "hello"

    def test_response_data_contains_emotion(self, mock_ai_service):
        mock_ai_service.process_interaction.return_value = _make_result(emotion="anger")
        resp = client.post("/api/v1/interact", json={"duration": 3, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert resp.json()["data"]["emotion"] == "anger"

    def test_response_data_contains_anger_level(self, mock_ai_service):
        mock_ai_service.process_interaction.return_value = _make_result(anger_level=5)
        resp = client.post("/api/v1/interact", json={"duration": 3, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert resp.json()["data"]["anger_level"] == 5

    def test_response_data_contains_ai_response(self, mock_ai_service):
        mock_ai_service.process_interaction.return_value = _make_result(ai_response="Calm down.")
        resp = client.post("/api/v1/interact", json={"duration": 3, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert resp.json()["data"]["ai_response"] == "Calm down."

    def test_silent_result_returns_200(self, mock_ai_service):
        mock_ai_service.process_interaction.return_value = PipelineResult(
            speech_detected=False, processing_time=0.1
        )
        resp = client.post("/api/v1/interact", json={"duration": 3, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert resp.status_code == 200
        assert resp.json()["data"]["speech_detected"] is False
        assert resp.json()["data"]["transcript"] is None

    def test_default_duration_used_when_omitted(self, mock_ai_service):
        mock_ai_service.process_interaction.return_value = _make_result()
        client.post("/api/v1/interact", json={"user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        mock_ai_service.process_interaction.assert_called_once_with(duration=5, user_id=uuid.UUID("1be481c6-b6c9-450b-870e-cf03fba9123f"), memory_service=ANY)

    def test_custom_duration_forwarded(self, mock_ai_service):
        mock_ai_service.process_interaction.return_value = _make_result()
        client.post("/api/v1/interact", json={"duration": 10, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        mock_ai_service.process_interaction.assert_called_once_with(duration=10, user_id=uuid.UUID("1be481c6-b6c9-450b-870e-cf03fba9123f"), memory_service=ANY)


# ── POST /api/v1/interact — Validation Errors ─────────────────────────────────

class TestInteractEndpointValidation:

    def test_duration_below_minimum_returns_422(self):
        resp = client.post("/api/v1/interact", json={"duration": 0, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert resp.status_code == 422

    def test_negative_duration_returns_422(self):
        resp = client.post("/api/v1/interact", json={"duration": -10, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert resp.status_code == 422

    def test_duration_above_maximum_returns_422(self):
        resp = client.post("/api/v1/interact", json={"duration": 99, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert resp.status_code == 422

    def test_non_integer_duration_returns_422(self):
        resp = client.post("/api/v1/interact", json={"duration": "fast", "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert resp.status_code == 422


# ── POST /api/v1/interact — Error Handling ────────────────────────────────────

class TestInteractEndpointErrors:

    def test_audio_error_returns_500(self, mock_ai_service):
        from app.audio.exceptions import AudioError
        mock_ai_service.process_interaction.side_effect = AudioError("Mic not found")
        resp = client.post("/api/v1/interact", json={"duration": 3, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert resp.status_code == 500
        assert "detail" in resp.json()

    def test_emotion_error_returns_500(self, mock_ai_service):
        from app.emotion.exceptions import EmotionDetectionError
        mock_ai_service.process_interaction.side_effect = EmotionDetectionError("Engine failed")
        resp = client.post("/api/v1/interact", json={"duration": 3, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert resp.status_code == 500

    def test_llm_rate_limit_returns_503(self, mock_ai_service):
        from app.llm.exceptions import LLMRateLimitError
        mock_ai_service.process_interaction.side_effect = LLMRateLimitError("Rate limited")
        resp = client.post("/api/v1/interact", json={"duration": 3, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert resp.status_code == 503

    def test_llm_error_returns_500(self, mock_ai_service):
        from app.llm.exceptions import LLMError
        mock_ai_service.process_interaction.side_effect = LLMError("LLM failed")
        resp = client.post("/api/v1/interact", json={"duration": 3, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert resp.status_code == 500

    def test_generic_exception_returns_500(self, mock_ai_service):
        mock_ai_service.process_interaction.side_effect = RuntimeError("Unexpected crash")
        safe_client = TestClient(app, raise_server_exceptions=False)
        resp = safe_client.post("/api/v1/interact", json={"duration": 3, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert resp.status_code == 500
        assert resp.json()["detail"] == "Internal server error."

    def test_error_response_has_detail_field(self, mock_ai_service):
        from app.llm.exceptions import LLMError
        mock_ai_service.process_interaction.side_effect = LLMError("Something broke")
        resp = client.post("/api/v1/interact", json={"duration": 3, "user_id": "1be481c6-b6c9-450b-870e-cf03fba9123f"})
        assert "detail" in resp.json()

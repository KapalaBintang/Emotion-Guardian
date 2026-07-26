"""
Unit tests for the /interact route, verifying database persistence behaviour.

All external dependencies (AIService, MemoryService) are mocked.
Tests cover:
 - Full pipeline result → log_interaction is called with correct args
 - Silent audio (no speech) → log_interaction is NOT called
 - Empty transcript → log_interaction is NOT called
"""
import pytest
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient

from app.schemas.decision import DecisionResult
from app.schemas.pipeline import PipelineResult


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def mock_ai_service(mocker):
    service = MagicMock()
    service.process_interaction.return_value = _make_full_result()
    return service


@pytest.fixture()
def mock_memory_service(mocker):
    service = MagicMock()
    service.get_or_create_user = AsyncMock(return_value=MagicMock(id="user-uuid-1"))
    service.get_active_conversation = AsyncMock(
        return_value=MagicMock(id="conv-uuid-1")
    )
    service.log_interaction = AsyncMock()
    return service


@pytest.fixture()
def client(mock_ai_service, mock_memory_service):
    """TestClient with all heavy dependencies overridden."""
    from main import app
    from app.api.dependencies import get_ai_service, get_memory_service

    app.dependency_overrides[get_ai_service] = lambda: mock_ai_service
    app.dependency_overrides[get_memory_service] = lambda: mock_memory_service
    yield TestClient(app)
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestInteractionRoute:

    def test_full_pipeline_persists_to_db(self, client, mock_ai_service, mock_memory_service):
        """When speech is detected and transcript is non-empty, log_interaction is called."""
        response = client.post("/api/v1/interact", json={"duration": 3, "username": "alice"})

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["data"]["transcript"] == "I am really angry"

        mock_memory_service.get_or_create_user.assert_awaited_once_with("alice")
        mock_memory_service.get_active_conversation.assert_awaited_once_with("user-uuid-1")
        mock_memory_service.log_interaction.assert_awaited_once_with(
            conversation_id="conv-uuid-1",
            user_text="I am really angry",
            ai_text="Take a breath.",
            emotion_label="anger",
            anger_level=3,
        )

    def test_no_speech_skips_db(self, client, mock_ai_service, mock_memory_service):
        """When no speech is detected, the DB must not be written to."""
        mock_ai_service.process_interaction.return_value = PipelineResult(
            speech_detected=False,
            processing_time=0.5,
        )

        response = client.post("/api/v1/interact", json={"duration": 3})
        assert response.status_code == 200
        mock_memory_service.log_interaction.assert_not_awaited()

    def test_empty_transcript_skips_db(self, client, mock_ai_service, mock_memory_service):
        """When transcript is empty (VAD false-positive), the DB must not be written to."""
        mock_ai_service.process_interaction.return_value = _make_full_result(
            transcript="", ai_response=""
        )

        response = client.post("/api/v1/interact", json={"duration": 3})
        assert response.status_code == 200
        mock_memory_service.log_interaction.assert_not_awaited()

    def test_default_username_is_used(self, client, mock_ai_service, mock_memory_service):
        """When username is omitted, the default value 'default' is used."""
        response = client.post("/api/v1/interact", json={"duration": 3})
        assert response.status_code == 200
        mock_memory_service.get_or_create_user.assert_awaited_once_with("default")

    def test_block_llm_decision_is_persisted(self, client, mock_ai_service, mock_memory_service):
        """Even when LLM is blocked by DecisionEngine, the interaction is persisted."""
        mock_ai_service.process_interaction.return_value = _make_full_result(
            ai_response="Your anger level is too high.",
            decision=_make_decision(system_action="block_llm"),
        )

        response = client.post("/api/v1/interact", json={"duration": 3, "username": "bob"})
        assert response.status_code == 200
        mock_memory_service.log_interaction.assert_awaited_once()

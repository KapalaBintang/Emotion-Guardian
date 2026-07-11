import os

import pytest

os.environ["GOOGLE_API_KEY"] = "fake_api_key_for_testing"

from fastapi.testclient import TestClient  # noqa: E402

from app.api.dependencies import get_ai_service  # noqa: E402
from app.schemas.pipeline import PipelineResult  # noqa: E402
from main import app  # noqa: E402

client = TestClient(app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_interaction_success(mocker):
    mock_service = mocker.MagicMock()
    mock_pipeline_result = PipelineResult(
        speech_detected=True,
        transcript="I am so angry",
        emotion="anger",
        anger_level=4,
        ai_response="Take a breath.",
        processing_time=1.2,
    )
    mock_service.process_interaction.return_value = mock_pipeline_result

    app.dependency_overrides[get_ai_service] = lambda: mock_service

    response = client.post("/api/v1/interact", json={"duration": 2})

    app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["data"]["speech_detected"] is True
    assert data["data"]["emotion"] == "anger"
    assert data["data"]["anger_level"] == 4


def test_interaction_validation_error():
    response = client.post("/api/v1/interact", json={"duration": -1})
    assert response.status_code == 422


def test_interaction_above_max_duration():
    response = client.post("/api/v1/interact", json={"duration": 99})
    assert response.status_code == 422

import pytest
import os
os.environ["GOOGLE_API_KEY"] = "fake_api_key_for_testing"

from fastapi.testclient import TestClient
from main import app
from app.api.dependencies import get_ai_service

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_interaction_success(mocker):
    mock_service = mocker.MagicMock()
    from app.schemas.pipeline import PipelineResult
    mock_pipeline_result = PipelineResult(
        speech_detected=True,
        transcript="I am so angry",
        emotion="anger",
        anger_level=4,
        ai_response="Take a breath.",
        processing_time=1.2
    )
    
    mock_service.process_interaction.return_value = mock_pipeline_result
    
    # Override the dependency
    app.dependency_overrides[get_ai_service] = lambda: mock_service
    
    response = client.post("/api/v1/interact", json={"duration": 2})
    
    # Clean up the override
    app.dependency_overrides.clear()
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["data"]["speech_detected"] is True
    assert data["data"]["emotion"] == "anger"

def test_interaction_validation_error():
    # Negative duration should fail validation
    response = client.post("/api/v1/interact", json={"duration": -1})
    assert response.status_code == 422 # Unprocessable Entity

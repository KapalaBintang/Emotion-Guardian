"""
Unit tests for all Pydantic schemas — validation, defaults, and field constraints.
"""
import pytest
from pydantic import ValidationError

from app.schemas.api import ErrorResponse, InteractionRequest, InteractionResponse
from app.schemas.audio import TranscriptionResult
from app.schemas.emotion import EmotionResult
from app.schemas.llm import LLMResponse
from app.schemas.pipeline import PipelineResult


class TestInteractionRequest:

    def test_default_duration(self):
        req = InteractionRequest()
        assert req.duration == 5

    def test_custom_duration(self):
        req = InteractionRequest(duration=10)
        assert req.duration == 10

    def test_duration_minimum_boundary(self):
        req = InteractionRequest(duration=1)
        assert req.duration == 1

    def test_duration_maximum_boundary(self):
        req = InteractionRequest(duration=30)
        assert req.duration == 30

    def test_duration_below_minimum_fails(self):
        with pytest.raises(ValidationError):
            InteractionRequest(duration=0)

    def test_duration_above_maximum_fails(self):
        with pytest.raises(ValidationError):
            InteractionRequest(duration=31)

    def test_negative_duration_fails(self):
        with pytest.raises(ValidationError):
            InteractionRequest(duration=-5)


class TestPipelineResult:

    def test_speech_detected_false_nulls_optional_fields(self):
        result = PipelineResult(speech_detected=False, processing_time=0.5)
        assert result.transcript is None
        assert result.emotion is None
        assert result.anger_level is None
        assert result.ai_response is None

    def test_full_result(self):
        result = PipelineResult(
            speech_detected=True,
            transcript="hello",
            emotion="anger",
            anger_level=3,
            ai_response="Calm down.",
            processing_time=1.2,
        )
        assert result.speech_detected is True
        assert result.anger_level == 3

    def test_processing_time_required(self):
        with pytest.raises(ValidationError):
            PipelineResult(speech_detected=True)


class TestEmotionResult:

    def test_valid_emotion_result(self):
        result = EmotionResult(emotion="anger", confidence=0.85, level=4)
        assert result.emotion == "anger"
        assert result.confidence == 0.85
        assert result.level == 4

    def test_neutral_emotion(self):
        result = EmotionResult(emotion="neutral", confidence=0.5, level=2)
        assert result.emotion == "neutral"


class TestTranscriptionResult:

    def test_valid_result(self):
        result = TranscriptionResult(text="Hello", language="en", processing_time=0.3)
        assert result.text == "Hello"
        assert result.language == "en"

    def test_empty_text_allowed(self):
        result = TranscriptionResult(text="", language="en", processing_time=0.1)
        assert result.text == ""


class TestLLMResponse:

    def test_response_with_tokens(self):
        r = LLMResponse(response="Take a breath.", prompt_tokens=10, completion_tokens=5)
        assert r.prompt_tokens == 10

    def test_response_without_tokens(self):
        r = LLMResponse(response="Stay calm.")
        assert r.prompt_tokens is None
        assert r.completion_tokens is None


class TestErrorResponse:

    def test_error_response(self):
        err = ErrorResponse(detail="Something went wrong.")
        assert err.detail == "Something went wrong."


class TestInteractionResponse:

    def test_interaction_response_structure(self):
        data = PipelineResult(
            speech_detected=True,
            transcript="test",
            emotion="neutral",
            anger_level=1,
            ai_response="Ok.",
            processing_time=0.5,
        )
        resp = InteractionResponse(status="success", data=data)
        assert resp.status == "success"
        assert resp.data.transcript == "test"

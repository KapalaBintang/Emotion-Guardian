"""
Unit tests for AIService — async pipeline branches, deterministic Level 5 LLM block,
MQTT notifications, and guaranteed temporary WAV file cleanup.
"""
import uuid
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.schemas.decision import DecisionResult
from app.schemas.pipeline import PipelineResult
from app.services.ai import AIService


def _make_service(
    mocker,
    tmp_path,
    *,
    recording_duration: float = 2.5,
    transcript_text: str = "I am furious",
    emotion_label: str = "anger",
    anger_level: int = 3,
    system_action: str = "proceed_to_llm",
    system_message: str | None = None,
    user_exists: bool = True,
    with_mqtt: bool = True,
):
    """Builds a fully-mocked async AIService and MemoryService."""
    audio_file = tmp_path / "test_recording.wav"
    audio_file.write_bytes(b"RIFFfake")

    endpoint_detector = mocker.MagicMock()
    endpoint_detector.record.return_value = {
        "Waiting for speech": 0.2,
        "Speech duration": recording_duration,
        "Silence duration": 0.5,
        "Recording duration": recording_duration,
        "Endpoint latency": 0.05,
    }

    vad = mocker.MagicMock()

    whisper = mocker.MagicMock()
    whisper.transcribe.return_value = mocker.MagicMock(text=transcript_text)

    emotion = mocker.MagicMock()
    emotion.analyze.return_value = mocker.MagicMock(
        emotion=emotion_label, level=anger_level, confidence=0.85
    )

    decision = mocker.MagicMock()
    decision.evaluate.return_value = DecisionResult(
        warning_level=3 if system_action == "block_llm" else 1,
        punishment_type="refusal" if system_action == "block_llm" else "none",
        reward_type="none",
        system_action=system_action,
        system_message=system_message,
        reasoning="Test reasoning",
    )

    llm = mocker.MagicMock()
    llm.chat = AsyncMock(return_value=mocker.MagicMock(response="Please take a deep breath."))

    mqtt = mocker.MagicMock() if with_mqtt else None
    if mqtt:
        mqtt.notify_high_anger = AsyncMock()
        mqtt.notify_processing = AsyncMock()
        mqtt.publish_action = AsyncMock()

    user_id = uuid.uuid4()
    conv_id = uuid.uuid4()

    memory_service = mocker.MagicMock()
    memory_service.get_user_by_id = AsyncMock(
        return_value=mocker.MagicMock(id=user_id) if user_exists else None
    )
    memory_service.get_active_conversation = AsyncMock(
        return_value=mocker.MagicMock(id=conv_id)
    )
    memory_service.get_conversation_history = AsyncMock(return_value=[])
    memory_service.log_interaction = AsyncMock()

    service = AIService(
        endpoint_detector=endpoint_detector,
        vad=vad,
        whisper=whisper,
        emotion_engine=emotion,
        decision_engine=decision,
        llm=llm,
        mqtt_service=mqtt,
    )

    return {
        "service": service,
        "audio_file": audio_file,
        "user_id": user_id,
        "conv_id": conv_id,
        "endpoint_detector": endpoint_detector,
        "whisper": whisper,
        "emotion": emotion,
        "decision": decision,
        "llm": llm,
        "mqtt": mqtt,
        "memory_service": memory_service,
    }


class TestAIService:

    @pytest.mark.asyncio
    async def test_full_pipeline_returns_pipeline_result(self, mocker, tmp_path):
        ctx = _make_service(mocker, tmp_path, anger_level=3)
        result = await ctx["service"].process_interaction(
            duration=5,
            user_id=ctx["user_id"],
            memory_service=ctx["memory_service"],
            temp_audio_path=ctx["audio_file"],
        )

        assert isinstance(result, PipelineResult)
        assert result.speech_detected is True
        assert result.transcript == "I am furious"
        assert result.emotion == "anger"
        assert result.anger_level == 3
        assert result.ai_response == "Please take a deep breath."
        assert result.processing_time >= 0.0
        ctx["llm"].chat.assert_awaited_once()
        ctx["memory_service"].log_interaction.assert_awaited_once()
        ctx["mqtt"].notify_processing.assert_awaited_once()
        ctx["mqtt"].publish_action.assert_awaited_once()
        ctx["mqtt"].notify_high_anger.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_level_4_triggers_early_high_anger_mqtt_notification(self, mocker, tmp_path):
        ctx = _make_service(mocker, tmp_path, anger_level=4)
        await ctx["service"].process_interaction(
            duration=5,
            user_id=ctx["user_id"],
            memory_service=ctx["memory_service"],
            temp_audio_path=ctx["audio_file"],
        )

        ctx["mqtt"].notify_high_anger.assert_awaited_once_with(4)
        ctx["llm"].chat.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_level_5_blocks_llm_deterministically(self, mocker, tmp_path):
        """At Level 5 (block_llm), LLM must NEVER be called; refusal is logged and sent to MQTT."""
        refusal = "Your anger level is too high. I will not respond to you in this state."
        ctx = _make_service(
            mocker,
            tmp_path,
            anger_level=5,
            system_action="block_llm",
            system_message=refusal,
        )
        result = await ctx["service"].process_interaction(
            duration=5,
            user_id=ctx["user_id"],
            memory_service=ctx["memory_service"],
            temp_audio_path=ctx["audio_file"],
        )

        assert result.ai_response == refusal
        assert result.decision.system_action == "block_llm"
        ctx["llm"].chat.assert_not_awaited()
        ctx["memory_service"].log_interaction.assert_awaited_once_with(
            conversation_id=ctx["conv_id"],
            user_text="I am furious",
            ai_text=refusal,
            emotion_label="anger",
            anger_level=5,
        )
        ctx["mqtt"].notify_high_anger.assert_awaited_once_with(5)
        ctx["mqtt"].publish_action.assert_awaited_once_with(
            emotion="anger", anger_level=5, message=refusal
        )

    @pytest.mark.asyncio
    async def test_unknown_user_raises_404_and_cleans_up_temp_file(self, mocker, tmp_path):
        ctx = _make_service(mocker, tmp_path, user_exists=False)

        with pytest.raises(HTTPException) as exc_info:
            await ctx["service"].process_interaction(
                duration=5,
                user_id=ctx["user_id"],
                memory_service=ctx["memory_service"],
                temp_audio_path=ctx["audio_file"],
            )

        assert exc_info.value.status_code == 404
        assert not ctx["audio_file"].exists()

    @pytest.mark.asyncio
    async def test_no_speech_short_circuits(self, mocker, tmp_path):
        ctx = _make_service(mocker, tmp_path, recording_duration=0)
        result = await ctx["service"].process_interaction(
            duration=5,
            user_id=ctx["user_id"],
            memory_service=ctx["memory_service"],
            temp_audio_path=ctx["audio_file"],
        )

        assert result.speech_detected is False
        assert result.transcript is None
        ctx["whisper"].transcribe.assert_not_called()
        ctx["emotion"].analyze.assert_not_called()
        ctx["llm"].chat.assert_not_awaited()
        ctx["memory_service"].log_interaction.assert_not_awaited()
        assert not ctx["audio_file"].exists()

    @pytest.mark.asyncio
    async def test_empty_transcript_short_circuits(self, mocker, tmp_path):
        ctx = _make_service(mocker, tmp_path, transcript_text="")
        result = await ctx["service"].process_interaction(
            duration=5,
            user_id=ctx["user_id"],
            memory_service=ctx["memory_service"],
            temp_audio_path=ctx["audio_file"],
        )

        assert result.speech_detected is True
        assert result.transcript == ""
        assert result.emotion is None
        ctx["emotion"].analyze.assert_not_called()
        ctx["llm"].chat.assert_not_awaited()
        assert not ctx["audio_file"].exists()

    @pytest.mark.asyncio
    async def test_temp_file_deleted_on_exception(self, mocker, tmp_path):
        """Privacy guarantee: temporary WAV file MUST be deleted even if Whisper/LLM crashes."""
        ctx = _make_service(mocker, tmp_path)
        ctx["whisper"].transcribe.side_effect = RuntimeError("Whisper crashed")

        with pytest.raises(RuntimeError, match="Whisper crashed"):
            await ctx["service"].process_interaction(
                duration=5,
                user_id=ctx["user_id"],
                memory_service=ctx["memory_service"],
                temp_audio_path=ctx["audio_file"],
            )

        assert not ctx["audio_file"].exists()

    @pytest.mark.asyncio
    async def test_default_unique_tempfile_created_and_deleted_on_error(self, mocker, tmp_path):
        """When temp_audio_path is omitted, a unique tempfile is created and removed on error."""
        ctx = _make_service(mocker, tmp_path)
        captured_paths: list[Path] = []

        def fake_record(output_path):
            captured_paths.append(Path(output_path))
            Path(output_path).write_bytes(b"RIFFtemp")
            raise RuntimeError("Mic failure")

        ctx["endpoint_detector"].record.side_effect = fake_record

        with pytest.raises(RuntimeError, match="Mic failure"):
            await ctx["service"].process_interaction(
                duration=5,
                user_id=ctx["user_id"],
                memory_service=ctx["memory_service"],
            )

        assert len(captured_paths) == 1
        assert captured_paths[0].name.startswith("emotion_guardian_")
        assert not captured_paths[0].exists()

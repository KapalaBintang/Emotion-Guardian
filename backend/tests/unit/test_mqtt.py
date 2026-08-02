"""
Unit tests for the MQTT integration layer.

Tests cover: models, topics, publisher, subscriber, and MQTTService.
All network I/O is mocked — no broker is required to run these tests.
"""
import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.mqtt.exceptions import MQTTPublishError
from app.mqtt.models import (
    ActionCompletedEvent,
    DeviceStatusEvent,
    HardwareErrorEvent,
    HeartbeatEvent,
    LEDCommand,
    OLEDCommand,
    ServoCommand,
    SpeakerCommand,
    SystemCommand,
)
from app.mqtt.topics import MQTTTopic


# ── Command Model Validation ──────────────────────────────────────────────────

class TestCommandModels:

    def test_led_command_defaults_are_valid(self):
        cmd = LEDCommand(color="#FF0000")
        assert cmd.color == "#FF0000"
        assert cmd.pattern == "solid"
        assert cmd.brightness == 255

    def test_led_command_brightness_clamped_by_pydantic(self):
        with pytest.raises(Exception):
            LEDCommand(color="red", brightness=300)

    def test_servo_command_valid_action(self):
        cmd = ServoCommand(action="warning_shake")
        assert cmd.action == "warning_shake"

    def test_servo_command_invalid_action_rejected(self):
        with pytest.raises(Exception):
            ServoCommand(action="dance")

    def test_oled_command_truncates_above_128_raises(self):
        with pytest.raises(Exception):
            OLEDCommand(text="x" * 129)

    def test_speaker_command_valid(self):
        cmd = SpeakerCommand(action="play_local", payload="hello.mp3")
        assert cmd.action == "play_local"

    def test_system_command_valid_actions(self):
        for action in ("reboot", "update_firmware", "deep_sleep", "ping"):
            cmd = SystemCommand(action=action)
            assert cmd.action == action

    def test_system_command_invalid_action_rejected(self):
        with pytest.raises(Exception):
            SystemCommand(action="self_destruct")


# ── Event Model Validation ────────────────────────────────────────────────────

class TestEventModels:

    def test_device_status_event_valid(self):
        event = DeviceStatusEvent(status="online", uptime_s=120, wifi_rssi=-60, free_heap=80000)
        assert event.status == "online"

    def test_device_status_invalid_status_rejected(self):
        with pytest.raises(Exception):
            DeviceStatusEvent(status="sleeping", uptime_s=0, wifi_rssi=-70, free_heap=0)

    def test_heartbeat_event_valid(self):
        event = HeartbeatEvent(timestamp=1700000000)
        assert event.timestamp == 1700000000

    def test_hardware_error_event_valid(self):
        event = HardwareErrorEvent(component="servo", error_code=42, message="Motor stall")
        assert event.component == "servo"

    def test_action_completed_event_valid(self):
        event = ActionCompletedEvent(action_id="abc123", component="oled", status="success")
        assert event.status == "success"

    def test_action_completed_invalid_status_rejected(self):
        with pytest.raises(Exception):
            ActionCompletedEvent(action_id="x", component="oled", status="partial")


# ── Topic Registry ────────────────────────────────────────────────────────────

class TestTopicRegistry:

    def test_all_topics_are_strings(self):
        for topic in MQTTTopic:
            assert isinstance(topic.value, str)

    def test_command_topics_have_guardian_prefix(self):
        command_topics = [t for t in MQTTTopic if t.name.startswith("CMD_")]
        for topic in command_topics:
            assert topic.value.startswith("guardian/") or topic.value.startswith("emotion_guardian/")

    def test_device_topics_have_device_prefix(self):
        device_topics = [t for t in MQTTTopic if t.name.startswith("DEVICE_")]
        for topic in device_topics:
            assert "device" in topic.value


# ── MQTTClient Offline Broker Handling ────────────────────────────────────────

class TestMQTTClientOffline:

    def test_publish_raises_when_disconnected(self):
        from app.mqtt.client import MQTTClient
        client = MQTTClient()
        # Not connected — _connected event is NOT set
        with pytest.raises(MQTTPublishError):
            asyncio.get_event_loop().run_until_complete(
                client.publish("test/topic", "hello")
            )

    def test_connection_loop_retries_on_error(self):
        """Ensures _connection_loop doesn't propagate exceptions to callers."""
        from app.mqtt.client import MQTTClient
        client = MQTTClient()
        client._stop_event.set()  # stop immediately after first iteration
        # Should not raise
        asyncio.get_event_loop().run_until_complete(client._connection_loop())


# ── Publisher Abstraction ─────────────────────────────────────────────────────

class TestPublisher:

    @pytest.fixture
    def publisher_with_mock_client(self, mocker):
        from app.mqtt.publisher import Publisher
        mock_client = mocker.MagicMock()
        mock_client.publish = AsyncMock()
        mock_client._connected.is_set.return_value = True
        mocker.patch("app.mqtt.publisher.MQTTClient.get_instance", return_value=mock_client)
        pub = Publisher()
        return pub, mock_client

    @pytest.mark.asyncio
    async def test_publish_led_calls_correct_topic(self, publisher_with_mock_client):
        pub, mock_client = publisher_with_mock_client
        await pub.publish_led(LEDCommand(color="#FF0000"))
        mock_client.publish.assert_awaited_once()
        topic_arg = mock_client.publish.call_args[0][0]
        assert topic_arg == MQTTTopic.CMD_LED.value

    @pytest.mark.asyncio
    async def test_publish_servo_calls_correct_topic(self, publisher_with_mock_client):
        pub, mock_client = publisher_with_mock_client
        await pub.publish_servo(ServoCommand(action="center"))
        topic_arg = mock_client.publish.call_args[0][0]
        assert topic_arg == MQTTTopic.CMD_SERVO.value

    @pytest.mark.asyncio
    async def test_publish_oled_calls_correct_topic(self, publisher_with_mock_client):
        pub, mock_client = publisher_with_mock_client
        await pub.publish_oled(OLEDCommand(text="Hello"))
        topic_arg = mock_client.publish.call_args[0][0]
        assert topic_arg == MQTTTopic.CMD_OLED.value

    @pytest.mark.asyncio
    async def test_publish_audio_calls_correct_topic(self, publisher_with_mock_client):
        pub, mock_client = publisher_with_mock_client
        await pub.publish_audio(SpeakerCommand(action="stop", payload=""))
        topic_arg = mock_client.publish.call_args[0][0]
        assert topic_arg == MQTTTopic.CMD_AUDIO.value

    @pytest.mark.asyncio
    async def test_publish_system_calls_correct_topic(self, publisher_with_mock_client):
        pub, mock_client = publisher_with_mock_client
        await pub.publish_system(SystemCommand(action="ping"))
        topic_arg = mock_client.publish.call_args[0][0]
        assert topic_arg == MQTTTopic.CMD_SYSTEM.value

    @pytest.mark.asyncio
    async def test_publish_action_calls_correct_topic(self, publisher_with_mock_client):
        from app.mqtt.models import DeviceActionCommand, HardwareBlock
        pub, mock_client = publisher_with_mock_client
        cmd = DeviceActionCommand(
            emotion="anger",
            anger_level=4,
            message="Test",
            hardware=HardwareBlock(led="red", servo="shake", speaker=3, oled=True)
        )
        await pub.publish_action(cmd)
        mock_client.publish.assert_awaited_once()
        topic_arg = mock_client.publish.call_args[0][0]
        assert topic_arg == MQTTTopic.CMD_ACTION.value


# ── Subscriber Routing ─────────────────────────────────────────────────────────

class TestSubscriber:

    @pytest.mark.asyncio
    async def test_malformed_payload_is_handled_gracefully(self, mocker):
        from app.mqtt.subscriber import Subscriber
        mocker.patch("app.mqtt.subscriber.MQTTClient.get_instance", return_value=MagicMock())
        sub = Subscriber()

        msg = MagicMock()
        msg.topic = MagicMock()
        msg.topic.__str__ = lambda self: MQTTTopic.DEVICE_STATUS.value
        msg.payload = b"not valid json {{{{"

        # Should not raise
        await sub._handle_message(msg)

    @pytest.mark.asyncio
    async def test_unknown_topic_does_not_raise(self, mocker):
        from app.mqtt.subscriber import Subscriber
        mocker.patch("app.mqtt.subscriber.MQTTClient.get_instance", return_value=MagicMock())
        sub = Subscriber()

        msg = MagicMock()
        msg.topic.__str__ = lambda self: "unknown/topic/xyz"
        msg.payload = json.dumps({"key": "value"}).encode()

        await sub._handle_message(msg)


# ── MQTTService Safe Publish ──────────────────────────────────────────────────

class TestMQTTService:

    @pytest.fixture
    def mqtt_service_with_mock_publisher(self, mocker):
        from app.services.mqtt_service import MQTTService
        mock_publisher = MagicMock()
        mock_publisher.publish_led = AsyncMock()
        mock_publisher.publish_servo = AsyncMock()
        mock_publisher.publish_oled = AsyncMock()
        mock_publisher.publish_audio = AsyncMock()
        mock_publisher.publish_system = AsyncMock()
        mock_publisher.publish_action = AsyncMock()
        mocker.patch("app.services.mqtt_service.Publisher", return_value=mock_publisher)
        mocker.patch("app.services.mqtt_service.MQTTClient.get_instance", return_value=MagicMock())
        service = MQTTService()
        return service, mock_publisher

    @pytest.mark.asyncio
    async def test_notify_processing_publishes_action(self, mqtt_service_with_mock_publisher):
        service, publisher = mqtt_service_with_mock_publisher
        await service.notify_processing()
        publisher.publish_action.assert_awaited_once()
        cmd = publisher.publish_action.call_args[0][0]
        assert cmd.message == "Thinking..."
        assert cmd.hardware.led == "yellow"
        assert cmd.hardware.servo == "center"

    @pytest.mark.asyncio
    async def test_publish_action_maps_anger_level_4(self, mqtt_service_with_mock_publisher):
        service, publisher = mqtt_service_with_mock_publisher
        await service.publish_action(emotion="anger", anger_level=4, message="Tarik napas.")
        publisher.publish_action.assert_awaited_once()
        cmd = publisher.publish_action.call_args[0][0]
        assert cmd.emotion == "anger"
        assert cmd.anger_level == 4
        assert cmd.hardware.led == "blink_red"
        assert cmd.hardware.servo == "warning"
        assert cmd.hardware.speaker == 3

    @pytest.mark.asyncio
    async def test_publish_action_maps_happy(self, mqtt_service_with_mock_publisher):
        service, publisher = mqtt_service_with_mock_publisher
        await service.publish_action(emotion="happy", anger_level=0, message="Nice work.")
        publisher.publish_action.assert_awaited_once()
        cmd = publisher.publish_action.call_args[0][0]
        assert cmd.hardware.led == "blue"
        assert cmd.hardware.servo == "none"

    @pytest.mark.asyncio
    async def test_publish_failure_is_swallowed_by_safe_publish(self, mqtt_service_with_mock_publisher):
        service, publisher = mqtt_service_with_mock_publisher
        publisher.publish_action.side_effect = MQTTPublishError("broker down")
        # Should NOT raise — safe_publish swallows errors
        await service.notify_calm()


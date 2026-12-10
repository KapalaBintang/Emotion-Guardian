"""
Unit tests for the MQTT integration layer.

Tests cover: models, topics, offline MQTTClient handling, Publisher, Subscriber, and MQTTService.
All network I/O is mocked — no broker is required to run these tests.
"""
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.mqtt.exceptions import MQTTPublishError
from app.mqtt.models import (
    ActionCompletedEvent,
    DeviceActionCommand,
    DeviceStatusEvent,
    HardwareBlock,
    HardwareErrorEvent,
    HeartbeatEvent,
    SystemCommand,
)
from app.mqtt.topics import MQTTTopic


# ── Command Model Validation ──────────────────────────────────────────────────

class TestCommandModels:

    def test_system_command_valid_actions(self):
        for action in ("reboot", "update_firmware", "deep_sleep", "ping"):
            cmd = SystemCommand(action=action)
            assert cmd.action == action

    def test_system_command_invalid_action_rejected(self):
        with pytest.raises(Exception):
            SystemCommand(action="self_destruct")

    def test_device_action_command_valid(self):
        cmd = DeviceActionCommand(
            emotion="anger",
            anger_level=4,
            message="Take a breath.",
            hardware=HardwareBlock(led="blink_red", servo="warning", speaker=4, oled=True),
        )
        assert cmd.anger_level == 4
        assert cmd.hardware.speaker == 4

    def test_device_action_command_rejects_out_of_range_level(self):
        with pytest.raises(Exception):
            DeviceActionCommand(
                emotion="anger",
                anger_level=6,
                message="Too high",
                hardware=HardwareBlock(led="red"),
            )


# ── Event Model Validation ────────────────────────────────────────────────────

class TestEventModels:

    def test_device_status_event_valid(self):
        event = DeviceStatusEvent(status="online", uptime_s=120, wifi_rssi=-60, free_heap=80000)
        assert event.status == "online"

    def test_device_status_invalid_status_rejected(self):
        with pytest.raises(Exception):
            DeviceStatusEvent(status="sleeping", uptime_s=0, wifi_rssi=-70, free_heap=0)

    def test_heartbeat_event_valid(self):
        event = HeartbeatEvent(
            device_id="guardian-001",
            status="online",
            wifi=True,
            mqtt=True,
            uptime_ms=12000,
            free_heap=200000,
        )
        assert event.uptime_ms == 12000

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

    def test_command_topics_have_namespace_prefix(self):
        command_topics = [t for t in MQTTTopic if t.name.startswith("CMD_")]
        for topic in command_topics:
            assert topic.value.startswith("emotion_guardian/")

    def test_device_topics_have_device_prefix(self):
        device_topics = [t for t in MQTTTopic if t.name.startswith("DEVICE_")]
        for topic in device_topics:
            assert "device" in topic.value


# ── MQTTClient Offline Broker Handling ────────────────────────────────────────

class TestMQTTClientOffline:

    @pytest.mark.asyncio
    async def test_publish_raises_when_disconnected(self):
        from app.mqtt.client import MQTTClient

        client = MQTTClient()
        with pytest.raises(MQTTPublishError):
            await client.publish("test/topic", "hello")

    @pytest.mark.asyncio
    async def test_connection_loop_exits_cleanly_when_stopped(self):
        from app.mqtt.client import MQTTClient

        client = MQTTClient()
        client._stop_event.set()
        await client._connection_loop()


# ── Publisher Abstraction ─────────────────────────────────────────────────────

class TestPublisher:

    @pytest.fixture
    def publisher_with_mock_client(self, mocker, mock_settings):
        from app.mqtt.publisher import Publisher

        mock_client = mocker.MagicMock()
        mock_client.publish = AsyncMock()
        mock_client._connected.is_set.return_value = True
        mocker.patch("app.mqtt.publisher.MQTTClient.get_instance", return_value=mock_client)
        mocker.patch("app.mqtt.publisher.get_settings", return_value=mock_settings)
        pub = Publisher()
        return pub, mock_client

    @pytest.mark.asyncio
    async def test_publish_system_calls_correct_topic(self, publisher_with_mock_client):
        pub, mock_client = publisher_with_mock_client
        await pub.publish_system(SystemCommand(action="ping"))
        mock_client.publish.assert_awaited_once()
        topic_arg = mock_client.publish.call_args[0][0]
        assert topic_arg == MQTTTopic.CMD_SYSTEM.value

    @pytest.mark.asyncio
    async def test_publish_action_calls_correct_topic(self, publisher_with_mock_client):
        pub, mock_client = publisher_with_mock_client
        cmd = DeviceActionCommand(
            emotion="anger",
            anger_level=4,
            message="Test",
            hardware=HardwareBlock(led="red", servo="shake", speaker=4, oled=True),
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
        msg.topic = MQTTTopic.DEVICE_STATUS.value
        msg.payload = b"not valid json {{{{"

        await sub._handle_message(msg)

    @pytest.mark.asyncio
    async def test_plain_online_status_handled(self, mocker):
        from app.mqtt.subscriber import Subscriber

        mocker.patch("app.mqtt.subscriber.MQTTClient.get_instance", return_value=MagicMock())
        sub = Subscriber()

        msg = MagicMock()
        msg.topic = MQTTTopic.DEVICE_STATUS.value
        msg.payload = b"online"

        await sub._handle_message(msg)

    @pytest.mark.asyncio
    async def test_heartbeat_event_routed(self, mocker):
        from app.mqtt.subscriber import Subscriber

        mocker.patch("app.mqtt.subscriber.MQTTClient.get_instance", return_value=MagicMock())
        sub = Subscriber()

        msg = MagicMock()
        msg.topic = MQTTTopic.DEVICE_HEARTBEAT.value
        msg.payload = json.dumps(
            {
                "device_id": "guardian-001",
                "status": "online",
                "wifi": True,
                "mqtt": True,
                "uptime_ms": 5000,
                "free_heap": 180000,
            }
        ).encode()

        await sub._handle_message(msg)

    @pytest.mark.asyncio
    async def test_unknown_topic_does_not_raise(self, mocker):
        from app.mqtt.subscriber import Subscriber

        mocker.patch("app.mqtt.subscriber.MQTTClient.get_instance", return_value=MagicMock())
        sub = Subscriber()

        msg = MagicMock()
        msg.topic = "unknown/topic/xyz"
        msg.payload = json.dumps({"key": "value"}).encode()

        await sub._handle_message(msg)


# ── MQTTService Safe Publish ──────────────────────────────────────────────────

class TestMQTTService:

    @pytest.fixture
    def mqtt_service_with_mock_publisher(self, mocker):
        from app.services.mqtt_service import MQTTService

        mock_publisher = MagicMock()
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
        await service.publish_action(emotion="anger", anger_level=4, message="Take a breath.")
        publisher.publish_action.assert_awaited_once()
        cmd = publisher.publish_action.call_args[0][0]
        assert cmd.emotion == "anger"
        assert cmd.anger_level == 4
        assert cmd.hardware.led == "blink_red"
        assert cmd.hardware.servo == "warning"
        assert cmd.hardware.speaker == 4

    @pytest.mark.asyncio
    async def test_publish_action_maps_anger_level_5(self, mqtt_service_with_mock_publisher):
        service, publisher = mqtt_service_with_mock_publisher
        await service.publish_action(emotion="anger", anger_level=5, message="Refusal.")
        cmd = publisher.publish_action.call_args[0][0]
        assert cmd.hardware.led == "rapid_flash_red"
        assert cmd.hardware.servo == "danger"
        assert cmd.hardware.speaker == 5

    @pytest.mark.asyncio
    async def test_publish_action_maps_happy(self, mqtt_service_with_mock_publisher):
        service, publisher = mqtt_service_with_mock_publisher
        await service.publish_action(emotion="happy", anger_level=0, message="Nice work.")
        cmd = publisher.publish_action.call_args[0][0]
        assert cmd.hardware.led == "blue"
        assert cmd.hardware.servo == "none"
        assert cmd.hardware.speaker == 1

    @pytest.mark.asyncio
    async def test_publish_failure_is_swallowed_by_safe_publish(self, mqtt_service_with_mock_publisher):
        service, publisher = mqtt_service_with_mock_publisher
        publisher.publish_action.side_effect = MQTTPublishError("broker down")
        # Must NOT raise — safe_publish swallows errors
        await service.publish_action(emotion="neutral", anger_level=1, message="Calm.")

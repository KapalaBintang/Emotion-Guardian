import json
import logging

import aiomqtt

from app.mqtt.client import MQTTClient
from app.mqtt.models import (
    ActionCompletedEvent,
    DeviceStatusEvent,
    HardwareErrorEvent,
    HeartbeatEvent,
)
from app.mqtt.topics import MQTTTopic

logger = logging.getLogger(__name__)


class Subscriber:
    """
    Listens to incoming MQTT messages from IoT devices and routes them to
    appropriate event handlers. Callbacks are invoked asynchronously.
    """

    def __init__(self):
        self._client = MQTTClient.get_instance()
        self._client.register_message_callback(self._handle_message)

    async def _handle_message(self, message: aiomqtt.Message) -> None:
        """Dispatch an incoming message to the appropriate typed handler."""
        topic = str(message.topic)
        raw_text = message.payload.decode("utf-8", errors="ignore").strip() if isinstance(message.payload, (bytes, bytearray)) else str(message.payload).strip()
        try:
            payload = json.loads(raw_text)
        except (json.JSONDecodeError, ValueError):
            if raw_text in ("online", "offline"):
                payload = {
                    "device_id": "guardian-001",
                    "status": raw_text,
                    "uptime_s": 0,
                    "wifi_rssi": 0,
                    "free_heap": 0,
                }
            else:
                logger.warning(f"Received malformed payload on topic {topic}: {raw_text}")
                return

        match topic:
            case MQTTTopic.DEVICE_STATUS.value:
                await self._on_device_status(payload)
            case MQTTTopic.DEVICE_HEARTBEAT.value:
                await self._on_heartbeat(payload)
            case MQTTTopic.DEVICE_EVENTS.value:
                await self._on_device_event(payload)
            case MQTTTopic.DEVICE_LOGS.value:
                await self._on_device_log(payload)
            case _:
                logger.debug(f"Unhandled topic: {topic}")

    async def _on_device_status(self, payload: dict) -> None:
        try:
            event = DeviceStatusEvent.model_validate(payload)
            logger.info(
                f"Device status: {event.status} | uptime={event.uptime_s}s | "
                f"wifi={event.wifi_rssi}dBm | heap={event.free_heap}B"
            )
        except Exception as e:
            logger.error(f"Invalid DeviceStatusEvent payload: {e}")

    async def _on_heartbeat(self, payload: dict) -> None:
        try:
            event = HeartbeatEvent.model_validate(payload)
            logger.debug(
                f"Heartbeat from {event.device_id} | status={event.status} | "
                f"uptime={event.uptime_ms}ms | heap={event.free_heap}B | "
                f"wifi={event.wifi} | mqtt={event.mqtt}"
            )
        except Exception as e:
            logger.error(f"Invalid HeartbeatEvent payload: {e}")

    async def _on_device_event(self, payload: dict) -> None:
        """Route generic device events — errors or action completions."""
        try:
            if "error_code" in payload:
                error_event = HardwareErrorEvent.model_validate(payload)
                logger.error(
                    f"Hardware error on {error_event.component}: "
                    f"[{error_event.error_code}] {error_event.message}"
                )
            else:
                completed_event = ActionCompletedEvent.model_validate(payload)
                logger.info(
                    f"Action {completed_event.action_id} on {completed_event.component}: "
                    f"{completed_event.status}"
                )
        except Exception as e:
            logger.error(f"Invalid device event payload: {e}")

    async def _on_device_log(self, payload: dict) -> None:
        logger.info(f"[ESP32 LOG] {payload.get('message', payload)}")

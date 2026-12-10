import logging
from typing import Literal

from app.mqtt.client import MQTTClient
from app.mqtt.exceptions import MQTTPublishError
from app.mqtt.models import (
    DeviceActionCommand,
    HardwareBlock,
    SystemCommand,
)
from app.mqtt.publisher import Publisher

logger = logging.getLogger(__name__)


class MQTTService:
    """
    High-level facade exposing domain-specific MQTT operations to the AI pipeline.

    The AI pipeline (AIService) must not know about MQTT topics or payload
    formats. It calls semantic methods like `publish_action` and this
    service translates that intent into the appropriate hardware commands.
    """

    def __init__(self) -> None:
        self._publisher = Publisher()
        self._client = MQTTClient.get_instance()

    @property
    def is_connected(self) -> bool:
        return self._client._connected.is_set()

    async def notify_interrupt(self) -> None:
        """Immediately halt audio/servo/LED output when the user interrupts playback."""
        action = DeviceActionCommand(
            emotion="neutral",
            anger_level=0,
            message="",
            hardware=HardwareBlock(
                led="off",
                servo="center",
                speaker=0,
                oled=False,
            ),
        )
        await self._safe_publish(self._publisher.publish_action, action)

    async def notify_processing(self) -> None:
        """Show 'Thinking...' on the OLED and set LED to yellow while the LLM works."""
        action = DeviceActionCommand(
            emotion="neutral",
            anger_level=0,
            message="Thinking...",
            hardware=HardwareBlock(
                led="yellow",
                servo="center",
                speaker=0,
                oled=True
            )
        )
        await self._safe_publish(self._publisher.publish_action, action)

    async def publish_action(self, emotion: str, anger_level: int, message: str) -> None:
        """Maps emotion and anger level to hardware states and publishes unified payload."""
        # 1. Map LED
        led_state = "green"
        if emotion == "anger" or anger_level >= 2:
            if anger_level >= 5:
                led_state = "rapid_flash_red"
            elif anger_level == 4:
                led_state = "blink_red"
            elif anger_level == 3:
                led_state = "red"
            elif anger_level == 2:
                led_state = "orange"
            elif anger_level == 1:
                led_state = "yellow"
        elif emotion == "happy":
            led_state = "blue"
        elif emotion == "sad":
            led_state = "purple"
        else:
            led_state = "green"

        # 2. Map Servo
        servo_state: Literal["center", "shake", "nod", "none", "warning", "danger", "calm"] = "center"
        if emotion == "anger":
            if anger_level >= 5:
                servo_state = "danger"
            elif anger_level >= 3:
                servo_state = "warning"
        elif emotion == "neutral" and anger_level <= 2:
            servo_state = "calm"
        else:
            servo_state = "none"

        # 3. Map Speaker track directly to anger level:
        # Level 0 or 1 -> Track 1 (0001.mp3)
        # Level 2      -> Track 2 (0002.mp3)
        # Level 3      -> Track 3 (0003.mp3)
        # Level 4      -> Track 4 (0004.mp3)
        # Level 5      -> Track 5 (0005.mp3)
        if anger_level <= 1:
            speaker_track = 1
        elif anger_level == 2:
            speaker_track = 2
        elif anger_level == 3:
            speaker_track = 3
        elif anger_level == 4:
            speaker_track = 4
        else:
            speaker_track = 5

        action = DeviceActionCommand(
            emotion=emotion,
            anger_level=anger_level,
            message=message,
            hardware=HardwareBlock(
                led=led_state,
                servo=servo_state,
                speaker=speaker_track,
                oled=True
            )
        )
        await self._safe_publish(self._publisher.publish_action, action)
        logger.info(f"Published unified action command (emotion={emotion}, level={anger_level})")

    async def notify_response_ready(self, response_text: str) -> None:
        """Deprecated: use publish_action directly. Kept for backward compatibility."""
        await self.publish_action(emotion="neutral", anger_level=0, message=response_text)

    async def notify_high_anger(self, anger_level: int) -> None:
        """Deprecated: use publish_action directly. Kept for backward compatibility."""
        await self.publish_action(emotion="anger", anger_level=anger_level, message="High anger warning!")

    async def notify_calm(self) -> None:
        """Deprecated: use publish_action directly. Kept for backward compatibility."""
        await self.publish_action(emotion="neutral", anger_level=0, message="Calm down.")

    async def notify_silence_detected(self) -> None:
        """Deprecated: use publish_action directly. Kept for backward compatibility."""
        await self.publish_action(emotion="neutral", anger_level=0, message="Silence detected.")

    async def publish_system(self, command: SystemCommand) -> None:
        await self._safe_publish(self._publisher.publish_system, command)

    async def _safe_publish(self, method, command) -> None:
        """Wraps publish calls to swallow MQTT errors without crashing the API."""
        try:
            await method(command)
        except MQTTPublishError as e:
            logger.error(f"MQTT publish failed silently: {e}")
        except Exception as e:
            logger.error(f"Unexpected MQTT error during publish: {e}", exc_info=True)

import logging

from app.mqtt.client import MQTTClient
from app.mqtt.exceptions import MQTTPublishError
from app.mqtt.models import (
    LEDCommand,
    OLEDCommand,
    ServoCommand,
    SpeakerCommand,
    SystemCommand,
)
from app.mqtt.publisher import Publisher

logger = logging.getLogger(__name__)


class MQTTService:
    """
    High-level facade exposing domain-specific MQTT operations to the AI pipeline.

    The AI pipeline (AIService) must not know about MQTT topics or payload
    formats. It calls semantic methods like `notify_response_ready` and this
    service translates that intent into the appropriate hardware commands.
    """

    def __init__(self) -> None:
        self._publisher = Publisher()
        self._client = MQTTClient.get_instance()

    @property
    def is_connected(self) -> bool:
        return self._client._connected.is_set()

    async def notify_processing(self) -> None:
        """Show 'Thinking...' on the OLED and set LED to yellow while the LLM works."""
        await self._safe_publish(
            self._publisher.publish_oled, OLEDCommand(text="Thinking...", icon="hourglass")
        )
        await self._safe_publish(
            self._publisher.publish_led, LEDCommand(color="#FFFF00", pattern="pulse")
        )

    async def notify_response_ready(self, response_text: str) -> None:
        """
        Deliver the AI response to the device:
        1. Show response on OLED.
        2. Play the AI response audio.
        3. Set LED to green (calm).
        """
        await self._safe_publish(
            self._publisher.publish_oled, OLEDCommand(text=response_text[:128])
        )
        await self._safe_publish(
            self._publisher.publish_audio,
            SpeakerCommand(action="play_local", payload=response_text),
        )
        await self._safe_publish(
            self._publisher.publish_led, LEDCommand(color="#00FF00", pattern="solid")
        )

    async def notify_high_anger(self, anger_level: int) -> None:
        """
        When anger is elevated, trigger a physical warning:
        - LED flashes red
        - Servo performs warning shake
        """
        await self._safe_publish(
            self._publisher.publish_led,
            LEDCommand(color="#FF0000", pattern="blink", duration_ms=5000),
        )
        await self._safe_publish(
            self._publisher.publish_servo,
            ServoCommand(action="warning_shake"),
        )
        logger.warning(f"High anger event published to device (level={anger_level})")

    async def notify_calm(self) -> None:
        """Signal device that the user has calmed down."""
        await self._safe_publish(
            self._publisher.publish_led, LEDCommand(color="#0000FF", pattern="solid")
        )
        await self._safe_publish(
            self._publisher.publish_servo, ServoCommand(action="calm_nod")
        )

    async def notify_silence_detected(self) -> None:
        """No speech was detected — show idle state."""
        await self._safe_publish(
            self._publisher.publish_led,
            LEDCommand(color="#444444", pattern="solid"),
        )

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

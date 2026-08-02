from app.core.config import get_settings
from app.mqtt.client import MQTTClient
from app.mqtt.models import (
    LEDCommand,
    OLEDCommand,
    ServoCommand,
    SpeakerCommand,
    SystemCommand,
)
from app.mqtt.topics import MQTTTopic


class Publisher:
    """Abstraction for publishing specific typed commands to the MQTT broker."""

    def __init__(self):
        self._client = MQTTClient.get_instance()
        self._settings = get_settings()

    async def publish_led(self, command: LEDCommand) -> None:
        await self._client.publish(
            MQTTTopic.CMD_LED.value,
            command,
            qos=self._settings.mqtt_qos,
            retain=self._settings.mqtt_retain,
        )

    async def publish_servo(self, command: ServoCommand) -> None:
        await self._client.publish(
            MQTTTopic.CMD_SERVO.value,
            command,
            qos=self._settings.mqtt_qos,
            retain=self._settings.mqtt_retain,
        )

    async def publish_oled(self, command: OLEDCommand) -> None:
        await self._client.publish(
            MQTTTopic.CMD_OLED.value,
            command,
            qos=self._settings.mqtt_qos,
            retain=self._settings.mqtt_retain,
        )

    async def publish_audio(self, command: SpeakerCommand) -> None:
        await self._client.publish(
            MQTTTopic.CMD_AUDIO.value,
            command,
            qos=self._settings.mqtt_qos,
            retain=self._settings.mqtt_retain,
        )

    async def publish_system(self, command: SystemCommand) -> None:
        await self._client.publish(
            MQTTTopic.CMD_SYSTEM.value,
            command,
            qos=self._settings.mqtt_qos,
            retain=self._settings.mqtt_retain,
        )

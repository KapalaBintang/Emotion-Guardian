import asyncio
import logging
import uuid
from typing import Callable, Awaitable

import aiomqtt
from pydantic import BaseModel

from app.core.config import get_settings
from app.mqtt.exceptions import MQTTPublishError

logger = logging.getLogger(__name__)


class MQTTClient:
    """
    Singleton manager for the MQTT connection.
    Handles automatic reconnects and provides a publish abstraction.
    """
    _instance = None

    def __init__(self, client_id: str | None = None):
        self.client: aiomqtt.Client | None = None
        self._connected = asyncio.Event()
        self._stop_event = asyncio.Event()
        self._loop_task: asyncio.Task | None = None
        self._callbacks: list[Callable[[aiomqtt.Message], Awaitable[None]]] = []
        self._custom_client_id = client_id

    @classmethod
    def get_instance(cls, client_id: str | None = None) -> "MQTTClient":
        if cls._instance is None:
            cls._instance = MQTTClient(client_id=client_id)
        return cls._instance

    def register_message_callback(self, callback: Callable[[aiomqtt.Message], Awaitable[None]]):
        """Register a callback for incoming messages."""
        self._callbacks.append(callback)

    async def start(self):
        """Start the background connection loop."""
        self._stop_event.clear()
        self._loop_task = asyncio.create_task(self._connection_loop())

    async def stop(self):
        """Stop the background connection loop and cleanly disconnect."""
        self._stop_event.set()
        if self._loop_task:
            self._loop_task.cancel()
            try:
                await self._loop_task
            except asyncio.CancelledError:
                pass

    async def _connection_loop(self):
        settings = get_settings()
        # Use a unique client ID per process instance to prevent broker kick-out collisions
        client_id = self._custom_client_id or f"{settings.mqtt_client_id}_{uuid.uuid4().hex[:6]}"
        
        while not self._stop_event.is_set():
            try:
                async with aiomqtt.Client(
                    hostname=settings.mqtt_host,
                    port=settings.mqtt_port,
                    username=settings.mqtt_username,
                    password=settings.mqtt_password,
                    keepalive=settings.mqtt_keepalive,
                    identifier=client_id,
                    tls_params=aiomqtt.TLSParameters() if settings.mqtt_tls else None,
                ) as client:
                    self.client = client
                    self._connected.set()
                    logger.info("MQTT connected")
                    
                    # Subscribe to all device events
                    await client.subscribe("emotion_guardian/device/#", qos=settings.mqtt_qos)
                    
                    async for message in client.messages:
                        for cb in self._callbacks:
                            # Spawn task for each callback to prevent blocking the message loop
                            asyncio.create_task(cb(message))
                            
            except aiomqtt.MqttError as e:
                self._connected.clear()
                self.client = None
                logger.warning(f"MQTT connection lost/error: {e}. Reconnecting in 3s...")
                await asyncio.sleep(3)
            except asyncio.CancelledError:
                self._connected.clear()
                logger.info("MQTT connection loop cancelled. Disconnected.")
                break
            except Exception as e:
                self._connected.clear()
                self.client = None
                logger.error(f"Unexpected MQTT loop error: {e}", exc_info=True)
                await asyncio.sleep(3)

    async def publish(self, topic: str, payload: BaseModel | str, qos: int = 1, retain: bool = False):
        """Publishes a payload to a topic. If payload is a BaseModel, it is serialized to JSON."""
        if not self._connected.is_set() or self.client is None:
            logger.error(f"MQTT not connected. Cannot publish to {topic}")
            raise MQTTPublishError("MQTT client is disconnected")
            
        try:
            raw_payload = payload.model_dump_json() if isinstance(payload, BaseModel) else str(payload)
            await self.client.publish(topic, payload=raw_payload, qos=qos, retain=retain)
            logger.info(f"Published {type(payload).__name__} to {topic}")
        except aiomqtt.MqttError as e:
            logger.error(f"Failed to publish to {topic}: {e}")
            raise MQTTPublishError(str(e)) from e

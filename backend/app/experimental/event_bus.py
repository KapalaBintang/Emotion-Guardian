"""
EXPERIMENTAL: In-memory async Pub/Sub EventBus for the prototype StreamPipeline.
Not wired into main.py.
"""
import asyncio
import logging
from dataclasses import dataclass
from typing import Any, Callable, Coroutine, Dict, List, Type

logger = logging.getLogger(__name__)

class Event:
    """Base class for all events."""
    pass

@dataclass
class SpeechStarted(Event):
    timestamp: float

@dataclass
class SpeechEnded(Event):
    audio_data: bytes
    timestamp: float

@dataclass
class TranscriptionCompleted(Event):
    text: str

@dataclass
class EmotionDetected(Event):
    emotion: str
    level: int

@dataclass
class DecisionGenerated(Event):
    system_action: str
    system_message: str
    decision_obj: Any = None

@dataclass
class LLMCompleted(Event):
    response: str

@dataclass
class HardwareTriggered(Event):
    action: str
    payload: Dict[str, Any]

class EventBus:
    """
    Decoupled Pub/Sub event bus.
    Routes events to registered asynchronous callbacks.
    """
    def __init__(self):
        self._subscribers: Dict[Type[Event], List[Callable[[Event], Coroutine[Any, Any, None]]]] = {}

    def subscribe(self, event_type: Type[Event], callback: Callable[[Event], Coroutine[Any, Any, None]]) -> None:
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)
        logger.debug(f"Subscribed {callback.__name__} to {event_type.__name__}")

    async def publish(self, event: Event) -> None:
        event_type = type(event)
        callbacks = self._subscribers.get(event_type, [])
        if not callbacks:
            logger.debug(f"No subscribers for {event_type.__name__}")
            return
            
        logger.debug(f"Publishing {event_type.__name__} to {len(callbacks)} subscribers")
        # Execute callbacks concurrently
        tasks = [asyncio.create_task(cb(event)) for cb in callbacks]
        # We don't await tasks here to avoid blocking the publisher, 
        # but we allow them to run on the event loop.

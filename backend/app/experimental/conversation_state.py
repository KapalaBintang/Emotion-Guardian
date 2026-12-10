"""
EXPERIMENTAL: Conversation state machine with cooldown enforcement for StreamPipeline.
Not wired into main.py.
"""
import logging
import time
from enum import Enum, auto
from typing import Optional

logger = logging.getLogger(__name__)

class ConversationState(Enum):
    LISTENING = auto()
    RECORDING = auto()
    THINKING = auto()
    SPEAKING = auto()
    COOLDOWN = auto()

class ConversationStateManager:
    """
    Manages the state of the conversation and enforces cooldowns.
    """
    def __init__(self, cooldown_ms: int):
        self.state = ConversationState.LISTENING
        self.cooldown_duration = cooldown_ms / 1000.0
        self.cooldown_start_time: float = 0.0

    def transition_to(self, new_state: ConversationState) -> bool:
        """
        Attempts to transition to a new state.
        Returns True if successful, False if blocked by a constraint (e.g., cooldown).
        """
        if self.state == ConversationState.COOLDOWN:
            if time.time() - self.cooldown_start_time < self.cooldown_duration:
                # Still in cooldown, cannot transition (unless forced to LISTENING)
                if new_state != ConversationState.LISTENING:
                    logger.debug(f"State transition to {new_state.name} blocked by cooldown.")
                    return False
            else:
                # Cooldown expired, automatically reset to LISTENING if not already transitioning there
                if new_state != ConversationState.LISTENING:
                    self.state = ConversationState.LISTENING

        logger.debug(f"State Transition: {self.state.name} -> {new_state.name}")
        self.state = new_state

        if self.state == ConversationState.COOLDOWN:
            self.cooldown_start_time = time.time()

        return True

    def reset_to_listening(self) -> None:
        """Forcefully resets the state to LISTENING."""
        logger.debug(f"State Reset: {self.state.name} -> LISTENING")
        self.state = ConversationState.LISTENING

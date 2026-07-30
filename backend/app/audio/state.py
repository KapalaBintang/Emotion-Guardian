from enum import Enum, auto
import logging

logger = logging.getLogger(__name__)

class RecordingState(Enum):
    IDLE = auto()
    WAITING_FOR_SPEECH = auto()
    RECORDING = auto()
    SILENCE_DETECTED = auto()
    ENDPOINT_REACHED = auto()
    COMPLETED = auto()


class RecordingStateMachine:
    """
    Deterministic state machine for endpoint detection recording.
    """

    def __init__(self) -> None:
        self.state = RecordingState.IDLE

    def start_listening(self) -> None:
        if self.state == RecordingState.IDLE:
            logger.debug("State transition: IDLE -> WAITING_FOR_SPEECH")
            self.state = RecordingState.WAITING_FOR_SPEECH

    def speech_detected(self) -> None:
        if self.state in (RecordingState.WAITING_FOR_SPEECH, RecordingState.SILENCE_DETECTED):
            logger.debug(f"State transition: {self.state.name} -> RECORDING")
            self.state = RecordingState.RECORDING

    def silence_detected(self) -> None:
        if self.state == RecordingState.RECORDING:
            logger.debug("State transition: RECORDING -> SILENCE_DETECTED")
            self.state = RecordingState.SILENCE_DETECTED

    def silence_timeout(self) -> None:
        if self.state in (RecordingState.WAITING_FOR_SPEECH, RecordingState.SILENCE_DETECTED):
            logger.debug(f"State transition: {self.state.name} -> ENDPOINT_REACHED")
            self.state = RecordingState.ENDPOINT_REACHED

    def max_length_reached(self) -> None:
        if self.state in (RecordingState.RECORDING, RecordingState.SILENCE_DETECTED, RecordingState.WAITING_FOR_SPEECH):
            logger.debug(f"State transition: {self.state.name} -> ENDPOINT_REACHED")
            self.state = RecordingState.ENDPOINT_REACHED

    def finish(self) -> None:
        if self.state != RecordingState.COMPLETED:
            logger.debug(f"State transition: {self.state.name} -> COMPLETED")
            self.state = RecordingState.COMPLETED

    def reset(self) -> None:
        logger.debug(f"State transition: {self.state.name} -> IDLE")
        self.state = RecordingState.IDLE

import logging
import queue
import time
from pathlib import Path

from app.audio.buffer import AudioBuffer
from app.audio.state import RecordingState, RecordingStateMachine
from app.audio.stream import VoiceStream
from app.audio.vad import VoiceActivityDetector
from app.core.config import get_settings

logger = logging.getLogger(__name__)


class EndpointDetector:
    """
    Coordinates streaming endpoint detection.
    Reads from VoiceStream, detects voice activity with VAD,
    manages state transitions, and saves the final audio.
    """

    def __init__(
        self,
        stream: VoiceStream,
        buffer: AudioBuffer,
        vad: VoiceActivityDetector,
        state_machine: RecordingStateMachine,
    ) -> None:
        self.stream = stream
        self.buffer = buffer
        self.vad = vad
        self.state_machine = state_machine
        self.settings = get_settings()

    def record(self, output_path: str | Path) -> dict[str, float]:
        """
        Starts the endpoint detection pipeline and blocks until recording completes.
        
        Returns:
            dict: Profiling metrics.
        """
        output_path = Path(output_path)
        
        self.buffer.clear()
        self.vad.reset_states()
        self.state_machine.reset()
        self.state_machine.start_listening()

        silence_start_time = 0.0
        waiting_start_time = time.perf_counter()
        recording_start_time = 0.0
        endpoint_detected_time = 0.0

        speech_duration = 0.0
        silence_duration_total = 0.0

        logger.info("Waiting for speech...")
        
        with self.stream:
            while self.state_machine.state != RecordingState.COMPLETED:
                try:
                    # Fetch chunk
                    chunk = self.stream.read_chunk(timeout=0.1)
                except queue.Empty:
                    continue
                
                # Check for speech
                has_speech = self.vad.detect_chunk(chunk, threshold=self.settings.speech_threshold)
                current_time = time.perf_counter()

                # Process state machine
                state = self.state_machine.state

                if state == RecordingState.WAITING_FOR_SPEECH:
                    if has_speech:
                        logger.info("Speech detected.")
                        logger.info("Recording started.")
                        self.state_machine.speech_detected()
                        recording_start_time = current_time
                        self.buffer.append(chunk)
                    elif (current_time - waiting_start_time) * 1000 >= self.settings.no_speech_timeout_ms:
                        logger.warning("No speech timeout reached.")
                        self.state_machine.silence_timeout()

                elif state == RecordingState.RECORDING:
                    self.buffer.append(chunk)
                    if not has_speech:
                        logger.info("Silence detected.")
                        self.state_machine.silence_detected()
                        silence_start_time = current_time
                    else:
                        speech_duration += len(chunk) / self.settings.sample_rate

                    # Check max length
                    if (current_time - recording_start_time) >= self.settings.max_recording_length_s:
                        logger.warning("Max recording length reached.")
                        self.state_machine.max_length_reached()

                elif state == RecordingState.SILENCE_DETECTED:
                    self.buffer.append(chunk)
                    silence_duration = (current_time - silence_start_time) * 1000

                    if has_speech:
                        logger.info("Speech continuing...")
                        silence_duration_total += (silence_duration / 1000.0)
                        self.state_machine.speech_detected()
                    elif silence_duration >= self.settings.silence_threshold_ms:
                        logger.info(f"Silence timer: {silence_duration:.0f} ms")
                        endpoint_detected_time = current_time
                        logger.info("Endpoint reached.")
                        self.state_machine.silence_timeout()
                        
                    # Check max length
                    if (current_time - recording_start_time) >= self.settings.max_recording_length_s:
                        logger.warning("Max recording length reached.")
                        endpoint_detected_time = current_time
                        self.state_machine.max_length_reached()

                if self.state_machine.state == RecordingState.ENDPOINT_REACHED:
                    self.state_machine.finish()

        logger.info("Recording finished.")
        
        # Save output
        self.buffer.save_to_wav(output_path)
        
        # Calculate final metrics
        recording_duration = current_time - recording_start_time if recording_start_time > 0 else 0
        waiting_duration = recording_start_time - waiting_start_time if recording_start_time > 0 else current_time - waiting_start_time
        endpoint_latency = (time.perf_counter() - endpoint_detected_time) * 1000 if endpoint_detected_time > 0 else 0

        logger.info(f"Recording duration: {recording_duration:.2f} seconds")
        logger.info(f"Endpoint latency: {endpoint_latency:.0f} ms")

        return {
            "Waiting for speech": waiting_duration,
            "Speech duration": speech_duration,
            "Silence duration": silence_duration_total,
            "Recording duration": recording_duration,
            "Endpoint latency": endpoint_latency / 1000.0,
        }

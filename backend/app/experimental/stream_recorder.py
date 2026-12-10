"""
EXPERIMENTAL: Continuous microphone stream recorder emitting EventBus speech events.
Not wired into main.py.
"""
import asyncio
import io
import logging
import time
from collections import deque
from typing import Optional

import numpy as np
import soundfile as sf

from app.audio.stream import VoiceStream
from app.audio.vad import VoiceActivityDetector
from app.core.config import get_settings
from app.experimental.event_bus import EventBus, SpeechEnded, SpeechStarted

logger = logging.getLogger(__name__)

class StreamRecorder:
    """
    Manages continuous microphone streaming, VAD chunk analysis,
    rolling audio buffers, and emits SpeechStarted/SpeechEnded events.
    """
    def __init__(self, event_bus: EventBus, vad: VoiceActivityDetector):
        self.event_bus = event_bus
        self.vad = vad
        self.settings = get_settings()

        self.sample_rate = self.settings.stream_sample_rate
        # Use the exact sample size Silero requires (e.g. 512 samples)
        self.chunk_size = self.settings.audio_chunk_size_samples
        
        # Pre-roll buffer to keep history before speech started
        pre_roll_chunks = max(1, int((self.settings.pre_roll_ms / 1000.0) * self.sample_rate / self.chunk_size))
        self.pre_roll_buffer = deque(maxlen=pre_roll_chunks)
        
        # Main recording buffer for the current utterance
        self.recording_buffer: list[np.ndarray] = []
        
        self.is_recording = False
        self.silence_start_time: Optional[float] = None
        self.recording_start_time: Optional[float] = None

        self.stream = VoiceStream(
            sample_rate=self.sample_rate,
            channels=self.settings.audio_channels,
            chunk_size=self.chunk_size
        )
        self._running = False
        self._task: Optional[asyncio.Task] = None

    def start(self):
        """Starts the continuous microphone stream and processing loop."""
        if self._running:
            return
            
        logger.info("Starting StreamRecorder...")
        self.stream.start()
        self.vad.reset_states()
        self._running = True
        self._task = asyncio.create_task(self._process_loop())

    def stop(self):
        """Stops the stream and processing loop."""
        if not self._running:
            return
            
        logger.info("Stopping StreamRecorder...")
        self._running = False
        self.stream.stop()
        if self._task:
            self._task.cancel()

    async def _process_loop(self):
        """Main loop pulling chunks from the VoiceStream queue and running VAD."""
        while self._running:
            try:
                # Use executor to avoid blocking the event loop on queue.get
                chunk = await asyncio.get_event_loop().run_in_executor(
                    None, self.stream.read_chunk, 0.1
                )
            except Exception:
                # Queue empty or timeout
                await asyncio.sleep(0.01)
                continue

            # Run VAD on the chunk
            is_speech = await asyncio.get_event_loop().run_in_executor(
                None, self.vad.detect_chunk, chunk, self.settings.speech_threshold
            )
            
            now = time.time()

            if self.is_recording:
                self.recording_buffer.append(chunk)

                # Check for silence timeout
                if not is_speech:
                    if self.silence_start_time is None:
                        self.silence_start_time = now
                    elif (now - self.silence_start_time) * 1000 >= self.settings.silence_threshold_ms:
                        await self._finish_recording(now)
                else:
                    self.silence_start_time = None
                    
                # Check for max utterance length timeout
                if self.recording_start_time and (now - self.recording_start_time) >= self.settings.max_utterance_seconds:
                    logger.warning("Max utterance length reached, forcing speech end.")
                    await self._finish_recording(now)

            else:
                self.pre_roll_buffer.append(chunk)

                if is_speech:
                    self.is_recording = True
                    self.recording_start_time = now
                    self.silence_start_time = None
                    
                    # Move pre-roll buffer into recording buffer
                    self.recording_buffer.extend(self.pre_roll_buffer)
                    
                    logger.debug("VAD detected speech. Started recording.")
                    await self.event_bus.publish(SpeechStarted(timestamp=now))

    async def _finish_recording(self, timestamp: float):
        """Finalizes the utterance and publishes SpeechEnded with WAV bytes."""
        logger.debug(f"VAD detected silence. Finished recording ({len(self.recording_buffer)} chunks).")
        self.is_recording = False
        
        if len(self.recording_buffer) > 0:
            # Concatenate all chunks
            audio_data = np.concatenate(self.recording_buffer)
            self.recording_buffer.clear()
            self.pre_roll_buffer.clear()
            self.vad.reset_states()

            # Encode to WAV bytes in memory
            # sf.write requires a file-like object, we can use io.BytesIO
            wav_io = io.BytesIO()
            # sf.write(wav_io, ...) expects file-like, but soundfile has `write` taking a file
            # Actually, `sf.write` takes a file name or file-like object
            try:
                # Must run in executor as sf.write might block slightly
                await asyncio.get_event_loop().run_in_executor(
                    None, self._write_wav_to_buffer, wav_io, audio_data
                )
                wav_bytes = wav_io.getvalue()
                await self.event_bus.publish(SpeechEnded(audio_data=wav_bytes, timestamp=timestamp))
            except Exception as e:
                logger.error(f"Failed to encode WAV: {e}")

    def _write_wav_to_buffer(self, wav_io: io.BytesIO, audio_data: np.ndarray):
        sf.write(wav_io, audio_data, self.sample_rate, format='WAV', subtype='PCM_16')
        wav_io.seek(0)

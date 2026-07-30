import logging
import queue
from typing import Optional

import numpy as np
import sounddevice as sd

logger = logging.getLogger(__name__)


class VoiceStream:
    """
    Manages continuous audio streaming from the microphone.
    Pushes chunks into a thread-safe queue for processing.
    """

    def __init__(self, sample_rate: int, channels: int, chunk_size: int) -> None:
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_size = chunk_size
        self._queue: queue.Queue[np.ndarray] = queue.Queue()
        self._stream: Optional[sd.InputStream] = None

    def _callback(
        self, indata: np.ndarray, frames: int, time_info: dict, status: sd.CallbackFlags
    ) -> None:
        """
        sounddevice callback for every new block of audio.
        """
        if status:
            logger.warning(f"Audio stream status: {status}")
        
        # Copy the data so we don't hold a reference to the sounddevice buffer
        self._queue.put(indata.copy())

    def start(self) -> None:
        """
        Starts the input stream.
        """
        if self._stream is not None:
            return
            
        logger.debug(f"Starting audio stream (chunk size: {self.chunk_size})")
        
        # Clear the queue from any previous runs
        while not self._queue.empty():
            self._queue.get()

        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype=np.float32,
            blocksize=self.chunk_size,
            callback=self._callback,
        )
        self._stream.start()

    def stop(self) -> None:
        """
        Stops the input stream.
        """
        if self._stream is not None:
            logger.debug("Stopping audio stream")
            self._stream.stop()
            self._stream.close()
            self._stream = None

    def read_chunk(self, timeout: float = 0.1) -> np.ndarray:
        """
        Reads a single chunk from the queue.
        Raises queue.Empty if no chunk is available within the timeout.
        """
        return self._queue.get(timeout=timeout)

    def __enter__(self) -> "VoiceStream":
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.stop()

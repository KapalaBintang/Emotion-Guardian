from collections import deque
import logging
from pathlib import Path

import numpy as np
import soundfile as sf

logger = logging.getLogger(__name__)


class AudioBuffer:
    """
    Efficiently buffers streaming audio chunks in memory using a deque.
    """

    def __init__(self, sample_rate: int, channels: int, max_length_s: int) -> None:
        self.sample_rate = sample_rate
        self.channels = channels
        self.max_length_s = max_length_s
        self._buffer: deque[np.ndarray] = deque()
        self._current_samples = 0
        self._max_samples = sample_rate * max_length_s

    def append(self, chunk: np.ndarray) -> None:
        """
        Appends a new chunk of audio to the buffer.
        Discards older chunks if max length is exceeded.
        """
        chunk_samples = len(chunk)
        self._buffer.append(chunk)
        self._current_samples += chunk_samples

        # Enforce max buffer size
        while self._current_samples > self._max_samples and self._buffer:
            removed = self._buffer.popleft()
            self._current_samples -= len(removed)

    def get_audio_data(self) -> np.ndarray:
        """
        Concatenates all buffered chunks into a single numpy array.
        """
        if not self._buffer:
            return np.array([], dtype=np.float32)
        return np.concatenate(self._buffer)

    def save_to_wav(self, output_path: str | Path) -> None:
        """
        Saves the buffered audio to a WAV file.
        """
        output_path = Path(output_path)
        audio_data = self.get_audio_data()
        try:
            sf.write(str(output_path), audio_data, self.sample_rate)
            logger.debug(f"Audio buffer saved to {output_path}")
        except Exception as e:
            logger.error(f"Failed to save audio buffer: {e}")
            raise

    def clear(self) -> None:
        """
        Clears the buffer.
        """
        self._buffer.clear()
        self._current_samples = 0

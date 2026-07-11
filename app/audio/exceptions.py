class AudioError(Exception):
    """Base exception for all audio-related errors."""
    pass

class AudioRecordingError(AudioError):
    """Exception raised for errors occurring during audio recording."""
    pass

class VADError(AudioError):
    """Exception raised for errors occurring during Voice Activity Detection."""
    pass

class WhisperError(AudioError):
    """Exception raised for errors occurring during speech recognition via Whisper."""
    pass

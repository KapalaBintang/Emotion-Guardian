import queue
import time
from unittest.mock import MagicMock

import numpy as np
import pytest

from app.audio.buffer import AudioBuffer
from app.audio.endpoint import EndpointDetector
from app.audio.state import RecordingState, RecordingStateMachine


class MockSettings:
    speech_threshold = 0.5
    silence_threshold_ms = 700
    no_speech_timeout_ms = 1000
    max_recording_length_s = 5
    sample_rate = 16000


@pytest.fixture
def detector():
    stream = MagicMock()
    stream.__enter__.return_value = stream
    
    # We yield chunks rapidly
    stream.read_chunk.return_value = np.zeros(512, dtype=np.float32)
    
    buffer = AudioBuffer(16000, 1, 30)
    vad = MagicMock()
    state_machine = RecordingStateMachine()
    
    det = EndpointDetector(stream, buffer, vad, state_machine)
    det.settings = MockSettings()
    
    # Patch time.perf_counter to control time manually
    det._mock_time = 0.0
    return det

def advance_time_and_run(det, time_step, has_speech, iterations=1):
    import time
    original_perf_counter = time.perf_counter
    
    try:
        def mock_perf_counter():
            return det._mock_time
        time.perf_counter = mock_perf_counter
        
        for _ in range(iterations):
            det._mock_time += time_step
            chunk = det.stream.read_chunk()
            det.vad.detect_chunk.return_value = has_speech
            
            # Replicate the loop logic manually for testing without blocking
            # This is a bit white-box, but necessary since record() blocks.
            # A better approach is to mock the stream to yield finite elements and raise an exception.
            pass
            
    finally:
        time.perf_counter = original_perf_counter


def test_no_speech(detector, monkeypatch, tmp_path):
    """
    Test that the detector times out if no speech is detected.
    """
    import time
    mock_time = 0.0
    def mock_perf_counter():
        nonlocal mock_time
        mock_time += 0.1 # Advance time 100ms per check
        return mock_time
        
    monkeypatch.setattr(time, "perf_counter", mock_perf_counter)
    
    detector.vad.detect_chunk.return_value = False
    
    metrics = detector.record(tmp_path / "no_speech.wav")
    
    assert detector.state_machine.state == RecordingState.COMPLETED
    assert metrics["Recording duration"] == 0
    assert metrics["Speech duration"] == 0


def test_short_sentence(detector, monkeypatch, tmp_path):
    """
    Test that a short sentence followed by silence triggers an endpoint.
    """
    import time
    mock_time = 0.0
    
    # Sequence of VAD outputs: 5 false, 10 true (speech), 8 false (silence)
    vad_sequence = [False]*5 + [True]*10 + [False]*8
    vad_iter = iter(vad_sequence)
    
    def mock_perf_counter():
        nonlocal mock_time
        mock_time += 0.1 # 100ms per tick
        return mock_time
        
    monkeypatch.setattr(time, "perf_counter", mock_perf_counter)
    
    def mock_detect_chunk(*args, **kwargs):
        try:
            return next(vad_iter)
        except StopIteration:
            return False
            
    detector.vad.detect_chunk.side_effect = mock_detect_chunk
    
    metrics = detector.record(tmp_path / "short.wav")
    
    assert detector.state_machine.state == RecordingState.COMPLETED
    assert metrics["Recording duration"] > 0
    assert metrics["Speech duration"] > 0


def test_pause_shorter_than_threshold(detector, monkeypatch, tmp_path):
    """
    Test that a short pause does not trigger endpoint.
    """
    import time
    mock_time = 0.0
    
    # 5 false, 5 true, 5 false (500ms < 700ms threshold), 5 true, 10 false (1000ms > 700ms)
    vad_sequence = [False]*5 + [True]*5 + [False]*5 + [True]*5 + [False]*10
    vad_iter = iter(vad_sequence)
    
    def mock_perf_counter():
        nonlocal mock_time
        mock_time += 0.1 
        return mock_time
        
    monkeypatch.setattr(time, "perf_counter", mock_perf_counter)
    detector.vad.detect_chunk.side_effect = lambda *a, **kw: next(vad_iter, False)
    
    metrics = detector.record(tmp_path / "short_pause.wav")
    
    assert metrics["Recording duration"] > 0
    assert metrics["Silence duration"] > 0
    assert metrics["Speech duration"] > 0

def test_pause_longer_than_threshold(detector, monkeypatch, tmp_path):
    """
    Test that a long pause triggers endpoint.
    """
    import time
    mock_time = 0.0
    
    # 5 false, 5 true, 10 false (1000ms > 700ms threshold)
    vad_sequence = [False]*5 + [True]*5 + [False]*10
    vad_iter = iter(vad_sequence)
    
    def mock_perf_counter():
        nonlocal mock_time
        mock_time += 0.1 
        return mock_time
        
    monkeypatch.setattr(time, "perf_counter", mock_perf_counter)
    detector.vad.detect_chunk.side_effect = lambda *a, **kw: next(vad_iter, False)
    
    metrics = detector.record(tmp_path / "long_pause.wav")
    
    assert metrics["Recording duration"] > 0
    assert metrics["Silence duration"] == 0 # no *resumed* silence, only the ending silence

def test_max_recording_length(detector, monkeypatch, tmp_path):
    """
    Test that recording stops when max length is reached.
    """
    import time
    mock_time = 0.0
    
    # Continuous speech that exceeds max length (5 seconds)
    vad_sequence = [False]*2 + [True]*60 # 60 * 0.1s = 6.0s
    vad_iter = iter(vad_sequence)
    
    def mock_perf_counter():
        nonlocal mock_time
        mock_time += 0.1 
        return mock_time
        
    monkeypatch.setattr(time, "perf_counter", mock_perf_counter)
    detector.vad.detect_chunk.side_effect = lambda *a, **kw: next(vad_iter, True)
    
    metrics = detector.record(tmp_path / "max_len.wav")
    
    # Wait, the threshold is 5s for MockSettings. max length check will trigger.
    assert metrics["Recording duration"] >= 4.9

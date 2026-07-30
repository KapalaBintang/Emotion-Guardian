import pytest
from app.audio.state import RecordingState, RecordingStateMachine

def test_initial_state():
    sm = RecordingStateMachine()
    assert sm.state == RecordingState.IDLE

def test_start_listening():
    sm = RecordingStateMachine()
    sm.start_listening()
    assert sm.state == RecordingState.WAITING_FOR_SPEECH

def test_speech_detected_from_waiting():
    sm = RecordingStateMachine()
    sm.start_listening()
    sm.speech_detected()
    assert sm.state == RecordingState.RECORDING

def test_silence_detected_from_recording():
    sm = RecordingStateMachine()
    sm.start_listening()
    sm.speech_detected()
    sm.silence_detected()
    assert sm.state == RecordingState.SILENCE_DETECTED

def test_speech_resumed_after_silence():
    sm = RecordingStateMachine()
    sm.start_listening()
    sm.speech_detected()
    sm.silence_detected()
    sm.speech_detected()
    assert sm.state == RecordingState.RECORDING

def test_endpoint_reached_from_silence():
    sm = RecordingStateMachine()
    sm.start_listening()
    sm.speech_detected()
    sm.silence_detected()
    sm.silence_timeout()
    assert sm.state == RecordingState.ENDPOINT_REACHED

def test_endpoint_reached_from_waiting_timeout():
    sm = RecordingStateMachine()
    sm.start_listening()
    sm.silence_timeout()
    assert sm.state == RecordingState.ENDPOINT_REACHED

def test_max_length_reached():
    sm = RecordingStateMachine()
    sm.start_listening()
    sm.speech_detected()
    sm.max_length_reached()
    assert sm.state == RecordingState.ENDPOINT_REACHED

def test_finish():
    sm = RecordingStateMachine()
    sm.start_listening()
    sm.speech_detected()
    sm.max_length_reached()
    sm.finish()
    assert sm.state == RecordingState.COMPLETED

def test_reset():
    sm = RecordingStateMachine()
    sm.start_listening()
    sm.speech_detected()
    sm.reset()
    assert sm.state == RecordingState.IDLE

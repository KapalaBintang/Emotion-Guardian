import pytest
import numpy as np
import torch
from app.audio.recorder import AudioRecorder
from app.audio.vad import VoiceActivityDetector
from app.audio.exceptions import AudioRecordingError, VADError

def test_audio_recorder_success(mocker):
    mocker.patch('sounddevice.rec', return_value=np.zeros(16000, dtype=np.float32))
    mocker.patch('sounddevice.wait')
    mocker.patch('soundfile.write')
    
    recorder = AudioRecorder(sample_rate=16000, channels=1)
    output_path = recorder.record(duration=1, output_path='dummy.wav')
    
    assert output_path == 'dummy.wav'

def test_audio_recorder_failure(mocker):
    mocker.patch('sounddevice.rec', side_effect=Exception("Recording failed"))
    
    recorder = AudioRecorder(sample_rate=16000, channels=1)
    with pytest.raises(AudioRecordingError):
        recorder.record(duration=1, output_path='dummy.wav')

def test_vad_success(mocker):
    mock_model = mocker.MagicMock()
    mock_utils = (
        mocker.MagicMock(return_value=[{'start': 0, 'end': 16000}]), # get_speech_timestamps
        None,
        mocker.MagicMock(return_value=torch.zeros(16000)), # read_audio
        None,
        None
    )
    mocker.patch('torch.hub.load', return_value=(mock_model, mock_utils))
    
    vad = VoiceActivityDetector()
    result = vad.detect('dummy.wav')
    
    assert result['speech_detected'] is True
    assert len(result['segments']) == 1

def test_vad_failure(mocker):
    mocker.patch('torch.hub.load', side_effect=Exception("Model load failed"))
    
    with pytest.raises(VADError):
        VoiceActivityDetector()

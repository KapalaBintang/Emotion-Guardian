import pytest
import numpy as np
import torch

from app.audio.exceptions import AudioRecordingError, VADError
from app.audio.recorder import AudioRecorder
from app.audio.vad import VoiceActivityDetector


def test_audio_recorder_success(mocker):
    mocker.patch("app.core.config.get_settings", return_value=mocker.MagicMock(
        sample_rate=16000, audio_channels=1
    ))
    mocker.patch("sounddevice.rec", return_value=np.zeros(16000, dtype=np.float32))
    mocker.patch("sounddevice.wait")
    mocker.patch("soundfile.write")

    recorder = AudioRecorder()
    output_path = recorder.record(duration=1, output_path="dummy.wav")

    assert str(output_path) == "dummy.wav"


def test_audio_recorder_failure(mocker):
    mocker.patch("app.core.config.get_settings", return_value=mocker.MagicMock(
        sample_rate=16000, audio_channels=1
    ))
    mocker.patch("sounddevice.rec", side_effect=Exception("Recording failed"))

    recorder = AudioRecorder()
    with pytest.raises(AudioRecordingError):
        recorder.record(duration=1, output_path="dummy.wav")


def test_vad_success(mocker):
    mock_model = mocker.MagicMock()
    mock_utils = (
        mocker.MagicMock(return_value=[{"start": 0, "end": 16000}]),
        None,
        mocker.MagicMock(return_value=torch.zeros(16000)),
        None,
        None,
    )
    mocker.patch("torch.hub.load", return_value=(mock_model, mock_utils))
    mocker.patch("app.core.config.get_settings", return_value=mocker.MagicMock(
        sample_rate=16000
    ))

    vad = VoiceActivityDetector()
    result = vad.detect("dummy.wav")

    assert result["speech_detected"] is True
    assert len(result["segments"]) == 1


def test_vad_failure(mocker):
    mocker.patch("torch.hub.load", side_effect=Exception("Model load failed"))
    mocker.patch("app.core.config.get_settings", return_value=mocker.MagicMock(
        sample_rate=16000
    ))

    with pytest.raises(VADError):
        VoiceActivityDetector()

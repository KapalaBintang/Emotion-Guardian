"""
Unit tests for AudioRecorder and VoiceActivityDetector.
"""
import numpy as np
import pytest

from app.audio.exceptions import AudioRecordingError, VADError
from app.audio.recorder import AudioRecorder
from app.audio.vad import VoiceActivityDetector


# ── AudioRecorder ─────────────────────────────────────────────────────────────

class TestAudioRecorder:
    def test_record_success(self, mocker, mock_settings):
        mocker.patch("sounddevice.rec", return_value=np.zeros(16000, dtype=np.float32))
        mocker.patch("sounddevice.wait")
        mocker.patch("soundfile.write")

        recorder = AudioRecorder()
        result = recorder.record(duration=1, output_path="dummy.wav")

        assert str(result) == "dummy.wav"

    def test_record_returns_path_object(self, mocker, mock_settings):
        mocker.patch("sounddevice.rec", return_value=np.zeros(16000, dtype=np.float32))
        mocker.patch("sounddevice.wait")
        mocker.patch("soundfile.write")

        from pathlib import Path
        recorder = AudioRecorder()
        result = recorder.record(duration=1, output_path="test.wav")

        assert isinstance(result, Path)

    def test_record_uses_settings_sample_rate(self, mocker):
        """AudioRecorder reads sample_rate from settings at construction time.

        Must patch `app.audio.recorder.get_settings` (the local name binding)
        rather than `app.core.config.get_settings` which the recorder has already
        imported and bound to its own namespace.
        """
        mock_s = mocker.MagicMock(sample_rate=44100, audio_channels=1)
        mocker.patch("app.audio.recorder.get_settings", return_value=mock_s)

        mock_rec = mocker.patch("sounddevice.rec", return_value=np.zeros(44100, dtype=np.float32))
        mocker.patch("sounddevice.wait")
        mocker.patch("soundfile.write")

        recorder = AudioRecorder()
        assert recorder.sample_rate == 44100
        recorder.record(duration=1, output_path="dummy.wav")

        call_kwargs = mock_rec.call_args[1]
        assert call_kwargs["samplerate"] == 44100

    def test_record_failure_raises_audio_recording_error(self, mocker, mock_settings):
        mocker.patch("sounddevice.rec", side_effect=Exception("Device not found"))

        recorder = AudioRecorder()
        with pytest.raises(AudioRecordingError, match="Failed to record audio"):
            recorder.record(duration=1, output_path="dummy.wav")

    def test_record_saves_to_specified_path(self, mocker, mock_settings, tmp_path):
        mocker.patch("sounddevice.rec", return_value=np.zeros(16000, dtype=np.float32))
        mocker.patch("sounddevice.wait")
        mock_write = mocker.patch("soundfile.write")

        output = tmp_path / "output.wav"
        recorder = AudioRecorder()
        recorder.record(duration=1, output_path=str(output))

        mock_write.assert_called_once()
        # call_args.args[0] is the first positional argument (the path string)
        written_path = mock_write.call_args.args[0]
        assert written_path == str(output)


# ── VoiceActivityDetector ─────────────────────────────────────────────────────

class TestVoiceActivityDetector:

    def _make_vad(self, mocker, speech_timestamps=None):
        mock_model = mocker.MagicMock()
        timestamps = speech_timestamps if speech_timestamps is not None else []
        mock_get_ts = mocker.MagicMock(return_value=timestamps)
        mock_utils = (mock_get_ts, None, None, None, None)
        mocker.patch("torch.hub.load", return_value=(mock_model, mock_utils))
        mocker.patch("app.core.config.get_settings", return_value=mocker.MagicMock(sample_rate=16000))
        # Mock soundfile.read so detect() never touches the filesystem
        mocker.patch("soundfile.read", return_value=(np.zeros(16000, dtype=np.float32), 16000))
        return VoiceActivityDetector()

    def test_detect_speech_present(self, mocker):
        vad = self._make_vad(mocker, speech_timestamps=[{"start": 0, "end": 16000}])
        result = vad.detect("dummy.wav")

        assert result["speech_detected"] is True
        assert len(result["segments"]) == 1
        assert result["segments"][0]["start"] == pytest.approx(0.0)
        assert result["segments"][0]["end"] == pytest.approx(1.0)

    def test_detect_no_speech(self, mocker):
        vad = self._make_vad(mocker, speech_timestamps=[])
        result = vad.detect("dummy.wav")

        assert result["speech_detected"] is False
        assert result["segments"] == []

    def test_detect_multiple_segments(self, mocker):
        vad = self._make_vad(mocker, speech_timestamps=[
            {"start": 0, "end": 8000},
            {"start": 12000, "end": 16000},
        ])
        result = vad.detect("dummy.wav")

        assert result["speech_detected"] is True
        assert len(result["segments"]) == 2

    def test_detect_failure_raises_vad_error(self, mocker):
        """If get_speech_timestamps raises, a VADError must be propagated."""
        mock_model = mocker.MagicMock()
        mock_get_ts = mocker.MagicMock(side_effect=RuntimeError("Model crash"))
        mock_utils = (mock_get_ts, None, None, None, None)
        mocker.patch("torch.hub.load", return_value=(mock_model, mock_utils))
        mocker.patch("app.core.config.get_settings", return_value=mocker.MagicMock(sample_rate=16000))
        mocker.patch("soundfile.read", return_value=(np.zeros(16000, dtype=np.float32), 16000))

        vad = VoiceActivityDetector()
        with pytest.raises(VADError, match="Failed to process VAD"):
            vad.detect("dummy.wav")

    def test_init_failure_raises_vad_error(self, mocker):
        mocker.patch("torch.hub.load", side_effect=RuntimeError("Download failed"))
        mocker.patch("app.core.config.get_settings", return_value=mocker.MagicMock(sample_rate=16000))

        with pytest.raises(VADError, match="Failed to load VAD model"):
            VoiceActivityDetector()
